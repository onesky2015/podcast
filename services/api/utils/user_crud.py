from sqlalchemy.orm import Session
from packages.shared_models.database.models import User as UserModel
from packages.shared_models.schemas.user import UserCreate
from services.api.utils.security import get_password_hash

def get_user_by_email(db: Session, email: str):
    """
    【获取用户】: 根据邮箱地址从数据库中获取用户对象。
    :param db: SQLAlchemy 数据库会话
    :param email: 用户的邮箱
    :return: UserModel 对象或 None
    """
    return db.query(UserModel).filter(UserModel.email == email).first()

def create_user(db: Session, user: UserCreate):
    """
    【创建用户】: 
    1. 使用 security 工具对密码进行哈希处理。
    2. 创建新的用户模型实例并设置默认角色。
    3. 添加到数据库并提交事务。
    :param db: SQLAlchemy 数据库会话
    :param user: 包含邮箱和明文密码的 UserCreate Pydantic 模型
    :return: 新创建的 UserModel 对象
    """
    # 确保密码被哈希
    hashed_password = get_password_hash(user.password)
    
    # 默认角色设置为 "user"
    db_user = UserModel(
        email=user.email,
        hashed_password=hashed_password,
        role="user"
    )
    
    # 将新用户添加到会话并提交，确保数据持久化
    db.add(db_user)
    db.commit() # <<<<<< 确保了数据库的提交操作
    db.refresh(db_user)
    
    return db_user
