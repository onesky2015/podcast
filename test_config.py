# test_config.py
"""验证环境变量和配置是否正确加载"""
import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

def test_config():
    """测试配置加载"""
    print("=" * 60)
    print("🔍 配置验证测试")
    print("=" * 60)
    
    try:
        from configs.settings import api_settings
        
        # 检查关键配置
        checks = [
            ("DATABASE_URL", api_settings.DATABASE_URL),
            ("REDIS_HOST", api_settings.REDIS_HOST),
            ("REDIS_PORT", api_settings.REDIS_PORT),
            ("SECRET_KEY", api_settings.SECRET_KEY),
            ("ALGORITHM", api_settings.ALGORITHM),
            ("ACCESS_TOKEN_EXPIRE_MINUTES", api_settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        ]
        
        print("\n📋 配置项检查：\n")
        all_ok = True
        
        for name, value in checks:
            value_str = str(value)
            # 敏感信息只显示前10个字符
            if name in ["SECRET_KEY", "DATABASE_URL", "GEMINI_API_KEY"]:
                display_value = value_str[:10] + "..." if len(value_str) > 10 else value_str
            else:
                display_value = value_str
            
            # 检查是否是默认值或空值
            is_default = False
            if name == "SECRET_KEY" and ("your-secret-key" in value_str or len(value_str) < 32):
                is_default = True
                all_ok = False
            elif name == "DATABASE_URL" and not value_str:
                is_default = True
                all_ok = False
            
            status = "⚠️  需要修改" if is_default else "✅ 正常"
            print(f"{status} {name:30} = {display_value}")
        
        print("\n" + "=" * 60)
        if all_ok:
            print("✅ 所有配置检查通过！")
            return True
        else:
            print("❌ 发现配置问题，请检查上述标记为⚠️的项")
            return False
            
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_config()
    sys.exit(0 if success else 1)
