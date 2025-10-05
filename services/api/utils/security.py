# services/api/utils/security.py
"""
安全工具：密码哈希、JWT Token生成和验证
"""
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from jose import JWTError, jwt
from passlib.context import CryptContext

from configs.settings import api_settings
from packages.shared_models.schemas.auth import TokenData


# 密码哈希上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证明文密码是否匹配哈希密码
    
    Args:
        plain_password: 明文密码
        hashed_password: 哈希后的密码
    
    Returns:
        是否匹配
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    生成密码哈希
    
    Args:
        password: 明文密码
    
    Returns:
        哈希后的密码
    
    Note:
        bcrypt限制密码最大长度为72字节，超长密码会被截断
    """
    # bcrypt有72字节限制，截断过长密码
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > 72:
        password = password_bytes[:72].decode('utf-8', errors='ignore')
    
    return pwd_context.hash(password)


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    创建JWT访问令牌
    
    Args:
        data: 要编码到Token中的数据（通常包含user_id, email等）
        expires_delta: 过期时间增量，默认使用配置中的值
    
    Returns:
        JWT Token字符串
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=api_settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    
    encoded_jwt = jwt.encode(
        to_encode,
        api_settings.SECRET_KEY,
        algorithm=api_settings.ALGORITHM
    )
    
    return encoded_jwt


def create_refresh_token(
    data: dict,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    创建JWT刷新令牌
    
    Args:
        data: 要编码到Token中的数据
        expires_delta: 过期时间增量，默认使用配置中的值
    
    Returns:
        JWT Refresh Token字符串
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            days=api_settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh"  # 标记为刷新令牌
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        api_settings.SECRET_KEY,
        algorithm=api_settings.ALGORITHM
    )
    
    return encoded_jwt


def decode_token(token: str) -> Optional[TokenData]:
    """
    解码JWT Token
    
    Args:
        token: JWT Token字符串
    
    Returns:
        解码后的TokenData，验证失败返回None
    """
    try:
        payload = jwt.decode(
            token,
            api_settings.SECRET_KEY,
            algorithms=[api_settings.ALGORITHM]
        )
        
        user_id_str: Optional[str] = payload.get("sub")
        email: Optional[str] = payload.get("email")
        scopes: list[str] = payload.get("scopes", [])
        
        if user_id_str is None:
            return None
        
        # 将字符串UUID转换为UUID对象
        try:
            user_id = UUID(user_id_str)
        except ValueError:
            return None
        
        token_data = TokenData(
            user_id=user_id,
            email=email,
            scopes=scopes
        )
        
        return token_data
        
    except JWTError:
        return None


def verify_token_expiry(token: str) -> bool:
    """
    验证Token是否过期
    
    Args:
        token: JWT Token字符串
    
    Returns:
        未过期返回True，已过期或无效返回False
    """
    try:
        payload = jwt.decode(
            token,
            api_settings.SECRET_KEY,
            algorithms=[api_settings.ALGORITHM]
        )
        
        exp = payload.get("exp")
        if exp is None:
            return False
        
        # 检查是否过期
        return datetime.fromtimestamp(exp) > datetime.utcnow()
        
    except JWTError:
        return False
