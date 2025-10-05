# test_auth_complete.py
"""完整认证流程测试"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

async def test_auth_flow():
    """测试完整认证流程"""
    print("=" * 60)
    print("🧪 完整认证流程测试")
    print("=" * 60)
    
    try:
        from packages.shared_models.database.session import init_db, close_db, get_db
        from packages.shared_models.database.models import User
        from services.api.utils.security import get_password_hash, verify_password, create_access_token
        from sqlalchemy import select
        import random
        
        # 初始化数据库
        print("\n📦 初始化数据库...")
        await init_db()
        print("   ✅ 数据库连接成功")
        
        # 获取数据库会话
        async for db in get_db():
            # 1. 创建测试用户
            print("\n👤 创建测试用户...")
            test_email = f"test_{random.randint(1000, 9999)}@example.com"
            test_password = "Test123456"
            
            hashed_password = get_password_hash(test_password)
            
            new_user = User(
                email=test_email,
                hashed_password=hashed_password,
                is_active=True
            )
            
            db.add(new_user)
            await db.commit()
            await db.refresh(new_user)
            
            print(f"   Email: {test_email}")
            print(f"   User ID: {new_user.id}")
            print(f"   ✅ 用户创建成功")
            
            # 2. 验证密码
            print("\n🔑 验证密码...")
            if verify_password(test_password, new_user.hashed_password):
                print("   ✅ 密码验证成功")
            else:
                print("   ❌ 密码验证失败")
                return False
            
            # 3. 生成Token
            print("\n🎫 生成访问令牌...")
            token_data = {
                "sub": str(new_user.id),
                "email": new_user.email
            }
            access_token = create_access_token(token_data)
            print(f"   Token: {access_token[:50]}...")
            print("   ✅ Token生成成功")
            
            # 4. 清理测试数据
            print("\n🧹 清理测试数据...")
            await db.delete(new_user)
            await db.commit()
            print("   ✅ 测试数据已清理")
            
            break
        
        # 关闭数据库
        await close_db()
        
        print("\n" + "=" * 60)
        print("✅ 所有认证流程测试通过！")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_auth_flow())
    sys.exit(0 if success else 1)
