import React, { useState } from 'react';
import { 
  Card, 
  Form, 
  Input, 
  Button, 
  Select, 
  message, 
  Progress,
  Space,
  Divider,
  Tag,
  Alert
} from 'antd';
import { 
  SoundOutlined, 
  UserOutlined,
  FileTextOutlined,
  ThunderboltOutlined 
} from '@ant-design/icons';
import { generatePodcast, getJobStatus } from '@/services/podcast';
import { history } from 'umi';

const { TextArea } = Input;
const { Option } = Select;

const PodcastGenerate: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [jobId, setJobId] = useState<string>('');
  const [statusMessage, setStatusMessage] = useState<string>('');

  const onFinish = async (values: any) => {
    setLoading(true);
    setProgress(0);
    setStatusMessage('正在提交任务...');

    try {
      const response = await generatePodcast({
        script: values.script,
        speaker_map: {
          [values.speaker1_name]: values.speaker1_voice,
          [values.speaker2_name]: values.speaker2_voice,
        },
        config: values.bgm_id ? {
          bgm_id: values.bgm_id,
          bgm_volume: values.bgm_volume || 0.3,
        } : undefined,
      });

      setJobId(response.job_id);
      message.success('任务已提交，开始生成播客！');
      setStatusMessage('任务已提交，正在队列中等待...');

      // 开始轮询状态
      pollJobStatus(response.job_id);
    } catch (error: any) {
      message.error(error.message || '提交失败，请重试');
      setLoading(false);
      setStatusMessage('');
    }
  };

  const pollJobStatus = async (id: string) => {
    const maxAttempts = 300; // 最多轮询5分钟（300次 * 1秒）
    let attempts = 0;

    const interval = setInterval(async () => {
      attempts++;
      
      if (attempts > maxAttempts) {
        clearInterval(interval);
        setLoading(false);
        message.error('任务超时，请稍后在任务列表中查看');
        return;
      }

      try {
        const status = await getJobStatus(id);
        setProgress(Math.round(status.progress * 100) / 100);
        setStatusMessage(status.detail_message || `处理中... ${status.progress.toFixed(1)}%`);

        if (status.status === 'complete') {
          clearInterval(interval);
          setLoading(false);
          message.success('播客生成完成！即将跳转到结果页面...');
          
          // 跳转到结果页面
          setTimeout(() => {
            history.push(`/podcast/result/${id}`);
          }, 1500);
        } else if (status.status === 'failed') {
          clearInterval(interval);
          setLoading(false);
          message.error('生成失败: ' + (status.detail_message || '未知错误'));
          setStatusMessage('生成失败，请重试');
        }
      } catch (error) {
        console.error('轮询状态失败:', error);
        // 继续轮询，不中断
      }
    }, 2000); // 每2秒轮询一次
  };

  return (
    <div style={{ padding: '24px' }}>
      <Card 
        title={
          <Space>
            <SoundOutlined style={{ fontSize: '24px', color: '#1890ff' }} />
            <span>AI播客生成</span>
          </Space>
        }
        extra={<Tag color="blue">双人对话模式</Tag>}
      >
        <Alert
          message="使用提示"
          description="请按照 '说话人：对话内容' 的格式输入脚本，每段对话换行分隔。系统将自动生成专业的双人对话播客。"
          type="info"
          showIcon
          closable
          style={{ marginBottom: 24 }}
        />

        <Form 
          form={form} 
          layout="vertical" 
          onFinish={onFinish}
          initialValues={{
            speaker1_voice: 'zephyr',
            speaker2_voice: 'puck',
            bgm_volume: 0.3,
          }}
        >
          {/* 脚本输入 */}
          <Form.Item
            name="script"
            label={
              <Space>
                <FileTextOutlined />
                <span>播客脚本</span>
              </Space>
            }
            rules={[
              { required: true, message: '请输入播客脚本' },
              { min: 10, message: '脚本内容至少10个字符' },
            ]}
          >
            <TextArea
              rows={12}
              placeholder={`示例格式：\n小星：大家好，欢迎收听本期AI技术分享节目！\n深蓝：今天我们来聊聊人工智能在播客制作中的应用。\n小星：没错，这个话题非常有趣...\n\n提示：每行一段对话，格式为"说话人：内容"`}
              showCount
              maxLength={5000}
            />
          </Form.Item>

          <Divider>说话人配置</Divider>

          {/* 说话人1 */}
          <div style={{ background: '#f0f2f5', padding: '16px', borderRadius: '8px', marginBottom: '16px' }}>
            <h4><UserOutlined /> 说话人 1</h4>
            <Form.Item
              name="speaker1_name"
              label="名称"
              rules={[{ required: true, message: '请输入说话人1的名称' }]}
            >
              <Input placeholder="例如：小星" prefix={<UserOutlined />} />
            </Form.Item>

            <Form.Item
              name="speaker1_voice"
              label="音色"
              rules={[{ required: true, message: '请选择音色' }]}
            >
              <Select placeholder="选择音色">
                <Option value="zephyr">Zephyr (温柔女声) ⭐推荐</Option>
                <Option value="kore">Kore (活泼女声)</Option>
                <Option value="puck">Puck (稳重男声)</Option>
                <Option value="charon">Charon (成熟男声)</Option>
              </Select>
            </Form.Item>
          </div>

          {/* 说话人2 */}
          <div style={{ background: '#f0f2f5', padding: '16px', borderRadius: '8px', marginBottom: '24px' }}>
            <h4><UserOutlined /> 说话人 2</h4>
            <Form.Item
              name="speaker2_name"
              label="名称"
              rules={[{ required: true, message: '请输入说话人2的名称' }]}
            >
              <Input placeholder="例如：深蓝" prefix={<UserOutlined />} />
            </Form.Item>

            <Form.Item
              name="speaker2_voice"
              label="音色"
              rules={[{ required: true, message: '请选择音色' }]}
            >
              <Select placeholder="选择音色">
                <Option value="puck">Puck (稳重男声) ⭐推荐</Option>
                <Option value="charon">Charon (成熟男声)</Option>
                <Option value="zephyr">Zephyr (温柔女声)</Option>
                <Option value="kore">Kore (活泼女声)</Option>
              </Select>
            </Form.Item>
          </div>

          {/* BGM配置（可选） */}
          <Divider>背景音乐（可选）</Divider>
          
          <Form.Item
            name="bgm_id"
            label="BGM选择"
          >
            <Select placeholder="不使用BGM" allowClear>
              <Option value="ambient1">环境音乐 1 - 轻松氛围</Option>
              <Option value="ambient2">环境音乐 2 - 专业严肃</Option>
              <Option value="tech1">科技音乐 - 未来感</Option>
              <Option value="soft1">轻音乐 - 舒缓放松</Option>
            </Select>
          </Form.Item>

          {/* 提交按钮 */}
          <Form.Item style={{ marginTop: '32px' }}>
            <Button 
              type="primary" 
              htmlType="submit" 
              loading={loading} 
              block 
              size="large"
              icon={<ThunderboltOutlined />}
            >
              {loading ? '生成中...' : '开始生成播客'}
            </Button>
          </Form.Item>

          {/* 进度显示 */}
          {loading && (
            <div style={{ marginTop: '24px' }}>
              <Progress
                percent={progress}
                status="active"
                strokeColor={{
                  '0%': '#108ee9',
                  '100%': '#87d068',
                }}
              />
              <div style={{ 
                textAlign: 'center', 
                marginTop: '12px',
                color: '#666',
                fontSize: '14px'
              }}>
                {statusMessage}
              </div>
              {jobId && (
                <Alert
                  message="任务ID"
                  description={
                    <div>
                      <code>{jobId}</code>
                      <div style={{ marginTop: '8px', fontSize: '12px', color: '#666' }}>
                        您可以稍后在"任务列表"中查看此任务
                      </div>
                    </div>
                  }
                  type="info"
                  style={{ marginTop: '16px' }}
                />
              )}
            </div>
          )}
        </Form>
      </Card>

      {/* 使用提示 */}
      <Card 
        title="💡 使用技巧" 
        style={{ marginTop: '24px' }}
        size="small"
      >
        <ul style={{ margin: 0, paddingLeft: '20px' }}>
          <li>脚本格式：每行一段对话，格式为"说话人：内容"</li>
          <li>说话人名称：必须与脚本中的名称完全一致（区分大小写）</li>
          <li>音色选择：建议选择不同性别的音色，增强对话感</li>
          <li>脚本长度：建议单次生成不超过5000字，约3-5分钟播客</li>
          <li>生成时间：根据脚本长度，通常需要30秒-2分钟</li>
        </ul>
      </Card>
    </div>
  );
};

export default PodcastGenerate;
