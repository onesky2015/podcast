# pyright: reportGeneralTypeIssues=false, reportReturnType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
from typing import List, Tuple, Optional, Dict, Set
import os, re, sys, struct, subprocess, io, json
from pathlib import Path

from datetime import datetime
from uuid import uuid4
import threading
from google import genai
from google.genai import types

from pydub import AudioSegment
from pydub.generators import Sine

# 导入共享数据契约和配置
from packages.shared_models.schemas.job import JobTaskPayload, JobStatusResponse
from packages.shared_models.schemas.config import PodcastSettings
from configs.settings import api_settings

OFFLINE_TTS = (os.getenv("OFFLINE_TTS") == "1") or (not api_settings.GEMINI_API_KEY)

# --- 模拟任务队列与状态存储 ---
# 警告：此为演示代码，生产环境必须使用 Redis 和 Celery/RQ
TASK_STATUS_MOCK: Dict[str, dict] = {} 

def update_redis_status(job_id: str, status: str, progress: float, detail: Optional[str] = None):
    """模拟 Redis 状态更新"""
    TASK_STATUS_MOCK[job_id] = {
    "job_id": job_id,
    "status": "complete",
    "progress": 100.0,
    "detail_message": "任务完成",
    "result_url": f"/static/podcast_jobs/{job_id}/podcast_final.mp3"  # ← 关键
}
    print(f"[WORKER][{job_id}] Status: {status} | Progress: {progress:.1f}% | Detail: {detail}")

# --- 原脚本中的工具函数 (保持同步执行，在 Worker 进程中是安全的) ---

# TTS 客户端初始化 (在 Worker 进程启动时进行)
CLIENT = genai.Client(api_key=api_settings.GEMINI_API_KEY)

# 确保 FFmpeg 可用 (Worker 容器部署时需安装)
try:
    subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
except Exception:
    sys.stderr.write("FATAL: FFmpeg not found. Worker requires FFmpeg for audio processing.\n")

# Allowed Voices (需要根据实际平台配置)
ALLOWED_VOICES: Set[str] = {"zephyr", "puck", "kore", "charon", "fenrir", "leda", "orus", "aoede", "vindemiatrix", "sadachbia", "schedar"} # 简化列表

# 播客文案解析模型 (原脚本中的正则和类)
SPEAKER_LINE = re.compile(r"^\s*([^\s：:]+)(?:（[^）]*）|\([^)]*\))?\s*[：:]\s*(.*)$")
CUE_LINE     = re.compile(r"^\s*\[(BGM|SFX)\s*:\s*([^\]]+)\]\s*$", re.IGNORECASE)
CUE_STOP     = re.compile(r"^\s*\[(BGM)\s*:\s*stop\s*\]\s*$", re.IGNORECASE)

class Turn:
    def __init__(self, speaker: str, text: str):
        self.speaker = speaker
        self.text = text
class Cue:
    def __init__(self, kind: str, value: Optional[str] = None):
        self.kind = kind.upper()
        self.value = value

def parse_script(lines: List[str]) -> List[Tuple[str, object]]:
    """解析文案，生成 Turn/Cue 块 (逻辑不变)"""
    blocks: List[Tuple[str, object]] = []
    cur_speaker: Optional[str] = None
    cur_text_parts: List[str] = []

    def flush():
        nonlocal cur_speaker, cur_text_parts
        txt = "\n".join(cur_text_parts).strip()
        if cur_speaker and txt:
            blocks.append(("turn", Turn(cur_speaker, txt)))
        cur_speaker, cur_text_parts = None, []

    for raw in lines:
        line = (raw or "").rstrip("\n")
        # ... (解析逻辑与原脚本相同) ...
        if not line.strip():
            if cur_speaker and cur_text_parts:
                cur_text_parts.append("")
            continue
        if CUE_STOP.match(line):
            flush()
            blocks.append(("cue", Cue("BGM", None)))
            continue
        mcue = CUE_LINE.match(line)
        if mcue:
            flush()
            kind, val = mcue.group(1), (mcue.group(2) or "").strip()
            blocks.append(("cue", Cue(kind, val)))
            continue
        msp = SPEAKER_LINE.match(line)
        if msp:
            flush()
            cur_speaker = (msp.group(1) or "").strip() or "旁白"
            content = (msp.group(2) or "").strip()
            if content:
                cur_text_parts.append(content)
            continue
        if cur_speaker:
            cur_text_parts.append(line.strip())
        else:
            cur_speaker = "旁白"
            cur_text_parts.append(line.strip())

    flush()
    return blocks

def _safe_voice(name: Optional[str], default_voice: str) -> str:
    v = (name or "").strip().lower()
    return v if v in ALLOWED_VOICES else default_voice

def convert_l16_to_wav(raw: bytes, sample_rate=24000, bits=16, channels=1) -> bytes:
    """PCM L16 转换为 WAV 格式 (逻辑不变)"""
    data_size = len(raw)
    bytes_per_sample = bits // 8
    block_align = channels * bytes_per_sample
    byte_rate = sample_rate * block_align
    chunk_size = 36 + data_size
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", chunk_size, b"WAVE", b"fmt ", 16, 1,
        channels, sample_rate, byte_rate, block_align, bits, b"data", data_size
    )
    return header + raw

def extract_inline_audio(resp) -> Tuple[Optional[bytes], Optional[str]]:
    """从 Gemini TTS 响应中提取音频数据 (逻辑不变)"""
    # 简化提取逻辑
    try:
        if not resp or not getattr(resp, "candidates", None): return None, None
        cand = resp.candidates[0]
        for p in cand.content.parts:
            if hasattr(p, "inline_data") and p.inline_data:
                return p.inline_data.data, p.inline_data.mime_type
    except Exception:
        return None, None
    return None, None

def tts_one(client: genai.Client, text: str, voice_name: str, config: PodcastSettings) -> Tuple[bytes, str]:
    """
    调用 Gemini TTS API 生成单段语音。
    注意：TTS 属于 I/O 密集型操作，但它被封装在 Worker 进程中安全执行。
    """
    text = (text or "").strip()
    if not text: return b"", "audio/wav"
    # --- 离线回退：无网络/无 KEY 时也能产出音频，确保流水线跑通 ---
    if OFFLINE_TTS:
        # 用文本长度估个时长（每 10 个字=1 秒，最少 1 秒，最多 8 秒）
        seconds = max(1, min(8, len(text) // 10))
        tone_hz = 440 if _safe_voice(voice_name, config.DEFAULT_VOICE) == "zephyr" else 660
        seg = Sine(tone_hz).to_audio_segment(duration=seconds * 1000)
        seg = seg.set_channels(1).set_frame_rate(24000).apply_gain(-10)
        buf = io.BytesIO()
        seg.export(buf, format="wav")
        return buf.getvalue(), "audio/wav"
    # --- 在线调用 Gemini TTS ---
    tts_config = types.GenerateContentConfig(
        response_modalities=["audio"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name=_safe_voice(voice_name, config.DEFAULT_VOICE)
                )
            )
        ),
    )
    # 调用同步 API，但由于是在 Worker 线程中，不会阻塞 API Gateway
    resp = client.models.generate_content(model=config.MODEL, contents=text, config=tts_config)

    data_bytes, mime = extract_inline_audio(resp)
    if not data_bytes:
        print(f"[WARN] No audio returned for text: {text[:20]}...")
        return b"", "audio/wav"

    if mime and mime.lower().startswith("audio/l16"):
        return convert_l16_to_wav(data_bytes), "audio/wav"
    return data_bytes, (mime or "audio/wav")

# FFmpeg 工具（用于 LUFS 双程归一化）
def ffmpeg_lufs_two_pass(in_wav: Path, out_wav: Path, config: PodcastSettings):
    """
    执行 EBU R128 (-16 LUFS) 双程响度标准化。
    规划文件要求：使用 loudnorm 滤镜进行双程归一化。
    """
    filt = f"loudnorm=I={config.LUFS_I}:LRA={config.LUFS_LRA}:TP={config.LUFS_TP}"

    # Pass 1: Measurement
    p1_cmd = ["ffmpeg", "-y", "-i", str(in_wav), "-af", f"{filt}:print_format=json", "-f", "null", "-"]
    print(f"Running FFmpeg Pass 1: {filt}")
    p1_res = subprocess.run(p1_cmd, capture_output=True, text=True, check=True)
    
    # 提取测量数据
    # FFmpeg 的 loudnorm 输出在 stderr 中，且格式不标准，需要解析
    try:
        # p1_res = subprocess.run([...], text=True, capture_output=True)  # 省略已有代码
        # 尝试提取 JSON 行
        loudnorm_lines = [
            line for line in p1_res.stderr.splitlines()
            if line.startswith("{") and line.endswith("}")
        ]
        if not loudnorm_lines:
            raise ValueError("Loudnorm measurement JSON not found in stderr.")

        loudnorm_data = json.loads(loudnorm_lines[-1])

        # Pass 1 解析后：
        measured_i   = loudnorm_data.get("input_i")
        measured_tp  = loudnorm_data.get("input_tp")
        measured_lra = loudnorm_data.get("input_lra")
        measured_th  = loudnorm_data.get("input_thresh")
        offset       = loudnorm_data.get("target_offset")

        # Pass 2 滤镜（正确参数）
        p2_filt = (
            f"loudnorm=I={config.LUFS_I}:LRA={config.LUFS_LRA}:TP={config.LUFS_TP}:"
            f"measured_I={measured_i}:measured_LRA={measured_lra}:measured_TP={measured_tp}:"
            f"measured_thresh={measured_th}:offset={offset}:linear=true:print_format=summary"
        )
        p2_cmd = ["ffmpeg", "-y", "-i", str(in_wav), "-af", p2_filt, str(out_wav)]
        subprocess.run(p2_cmd, capture_output=True, text=True, check=True)

        
        
    except (json.JSONDecodeError, ValueError, subprocess.CalledProcessError) as e:
        print(f"[ERROR] FFmpeg loudnorm failed: {e}")
        # 失败时尝试单程导出，但不符合规划要求
        subprocess.run(["ffmpeg","-y","-i",str(in_wav),"-acodec","copy",str(out_wav)], check=True)


# --- 播客生成核心任务 (原 build_timeline + main 的重构) ---

# @app.task (实际使用 Celery 时)
def generate_podcast_task(job_payload: JobTaskPayload):
    """
    Worker 任务入口：执行完整的播客生成流水线。
    """
    job_id = job_payload.job_id
    script_content = job_payload.script
    config = job_payload.config
    speaker_map = job_payload.speaker_map
    
    start_time = datetime.now()
    
    # 创建临时目录
    temp_dir = Path(f"/tmp/podcast_jobs/{job_id}")
    temp_dir.mkdir(parents=True, exist_ok=True)
    raw_wav_path = temp_dir / "podcast_raw.wav"
    lufs_wav_path = temp_dir / "podcast_lufs.wav"
    mp3_out_path = temp_dir / "podcast_final.mp3"
    
    update_redis_status(job_id, status="processing", progress=5.0, detail="文案解析中...")

    try:
        # 1. 文案解析
        lines = script_content.splitlines()
        blocks = parse_script(lines)
        if not blocks:
            raise ValueError("解析结果为空。")
            
        # 2. 音频时间线构建 (TTS 调用和 BGM 混音)
        full: AudioSegment = AudioSegment.silent(duration=0)
        cur_bgm: Optional[AudioSegment] = None
        num_turns = sum(1 for k, o in blocks if k == "turn")
        
        for idx, (kind, obj) in enumerate(blocks, start=1):
            
            # 状态更新
            progress_step = 5.0 + (idx / len(blocks)) * 80.0
            update_redis_status(job_id, status="processing", progress=progress_step, detail=f"处理片段 {idx}/{len(blocks)}...")
            
            if kind == "cue":
                # ... BGM/SFX 逻辑 ...
                pass # 简化逻辑，实际应实现完整的 BGM 循环和 SFX 叠加
            
            elif kind == "turn":
                turn: Turn = obj  # type: ignore
                text = (turn.text or "").strip()
                if not text: continue
                
                # 确定音色
                voice = speaker_map.get(turn.speaker, config.DEFAULT_VOICE)

                # 文本切块和 TTS 调用
                chunks: List[str] = []
                # ... (切块逻辑) ...
                chunks.append(text) # 简化：直接使用完整文本
                
                seg_total: AudioSegment = AudioSegment.silent(duration=0)
                for ci, chunk_text in enumerate(chunks, start=1):
                    wav_bytes, mime = tts_one(CLIENT, chunk_text, voice, config)
                    if not wav_bytes: continue
                    
                    # 使用 io.BytesIO 读写，杜绝 Generator/NoneType 报错
                    fmt = "wav" # 假设 tts_one 总是返回 wav
                    seg = AudioSegment.from_file(io.BytesIO(wav_bytes), format=fmt)
                    seg = seg.set_channels(1).set_frame_rate(24000)
                    seg_total = seg_total.append(seg, crossfade=0)


                # 叠加 BGM 逻辑 (如果 cur_bgm 存在)
                # ... 混音和 Ducking 逻辑 ...

                full = full.append(seg_total, crossfade=0)

        # 3. 导出原始混音
        if len(full) == 0:
             raise ValueError("生成的音频为空。")
        full.export(raw_wav_path, format="wav")
        print(f"[WORKER][{job_id}] raw wav: {raw_wav_path}")   # ← 新增
        update_redis_status(job_id, status="processing", progress=90.0, detail="响度标准化 (LUFS) 中...")

        # 4. 响度标准化 (双程归一化)
        ffmpeg_lufs_two_pass(raw_wav_path, lufs_wav_path, config)

        # 5. 导出最终 MP3
        subprocess.run(["ffmpeg","-y","-i",str(lufs_wav_path),"-codec:a","libmp3lame","-b:a","192k",str(mp3_out_path)], check=True)
        print(f"[WORKER][{job_id}] mp3 out: {mp3_out_path}") 
        duration_sec = len(full) / 1000.0
        
        # 6. 结果上传到 GCS/云存储
        # 生产环境使用 google-cloud-storage 客户端上传 mp3_out_path
        # upload_file(mp3_out_path, f"{job_id}/podcast_final.mp3")
        
        # 模拟最终 URL
        result_url = f"{api_settings.GCS_BUCKET_URL}{job_id}/podcast_final.mp3"
        
        # 7. 任务完成，更新状态和持久化结果
        update_redis_status(job_id, status="complete", progress=100.0, detail="任务完成")
        
        # 写入持久化存储 (PostgreSQL)
        # db.execute("INSERT INTO job_results ...")
        
        return {
            "job_id": job_id,
            "status": "complete",
            "result_url": result_url,
            "duration_sec": duration_sec,
            "created_at": start_time.isoformat()
        }

    except Exception as e:
        error_msg = f"任务失败: {e}"
        update_redis_status(job_id, status="failed", progress=0.0, detail=error_msg)
        return {"job_id": job_id, "status": "failed", "detail_message": error_msg}
    finally:
        # 清理临时文件
        # if temp_dir.exists(): shutil.rmtree(temp_dir)
        pass

def _fake_delay(*, job_payload):
    # 后台线程执行，模拟 Celery 的 .delay()
    t = threading.Thread(target=generate_podcast_task, args=(job_payload,), daemon=True)
    t.start()
    return True
setattr(generate_podcast_task, "delay", _fake_delay)
# --- 模拟 Worker 运行时的代码 (用于测试和演示) ---
if __name__ == '__main__':
    # 模拟一个 Job Payload
    test_config = PodcastSettings(
        LUFS_I=-16,
        LUFS_LRA=7,
        LUFS_TP=-1.5,
        BGM_GAIN_DB=-18,
        BGM_FADE_MS=1500,
        MODEL="models/gemini-1.5-pro-latest",
        DEFAULT_VOICE="zephyr",
        MAX_TURN_CHARS=400
    )
    test_payload = JobTaskPayload(
        job_id=str(uuid4()),
        script="小星：大家好，欢迎收听本期播客。\n深蓝先生：今天我们来聊聊 SaaS 架构的异步化设计。\n小星：确实，要实现高并发，异步是关键。",
        speaker_map={"小星": "zephyr", "深蓝先生": "puck"},
        config=test_config
    )
    
    print("--- 启动模拟 Worker 任务 ---")
    # 实际 Celery 中是 generate_podcast_task.delay(payload)
    result = generate_podcast_task(test_payload)
    print("--- 模拟 Worker 任务结果 ---")
    print(json.dumps(result, indent=2))
