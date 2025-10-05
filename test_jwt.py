# test_jwt.py
"""测试JWT Token生成和验证"""
import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent))

def test_jwt():
    """测试JWT功能"""
    print("=" * 60)
    print("🔐 JWT认证测试")
    print("=" * 60)
    
    try:
        from services.api.utils.security import create_access_token, decode_token
        from packages.shared_models.schemas.auth import TokenData
        
        # 测试数据
        test_user_id = str(uuid4())
        test_email = "test@example.com"
        
        print(f"\n📝 测试用户:")
        print(f"   User ID: {test_user_id}")
        print(f"   Email: {test_email}")
        
        # 生成Token
        print("\n🔨 生成Access Token...")
        token_data = {
            "sub": test_user_id,
            "email": test_email,
            "scopes": ["user"]
        }
        access_token = create_access_token(token_data)
        print(f"   Token: {access_token[:50]}...")
        
        # 验证Token
        print("\n🔍 验证Token...")
        decoded = decode_token(access_token)
        
        if decoded is None:
            print("❌ Token验证失败！")
            return False
        
        print(f"   User ID: {decoded.user_id}")
        print(f"   Email: {decoded.email}")
        print(f"   Scopes: {decoded.scopes}")
        
        # 验证数据一致性
        if str(decoded.user_id) == test_user_id and decoded.email == test_email:
            print("\n✅ JWT测试通过！Token生成和验证功能正常")
            return True
        else:
            print("\n❌ 数据不一致！")
            return False
            
    except Exception as e:
        print(f"\n❌ JWT测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_jwt()
    sys.exit(0 if success else 1)
