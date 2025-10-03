# services/worker/clients/gcs_client.py
"""
Google Cloud Storage客户端
用于上传播客文件到云存储
"""
from pathlib import Path
from typing import Optional
from google.cloud import storage
from google.cloud.exceptions import GoogleCloudError

from configs.settings import api_settings


class GCSClient:
    """Google Cloud Storage客户端封装"""
    
    def __init__(
        self,
        bucket_name: Optional[str] = None,
        credentials_path: Optional[str] = None
    ):
        """
        初始化GCS客户端
        
        Args:
            bucket_name: 存储桶名称，默认使用配置
            credentials_path: 服务账号JSON密钥路径，默认使用配置
        """
        self.bucket_name = bucket_name or api_settings.GCS_BUCKET_NAME
        
        # 初始化客户端
        if credentials_path or api_settings.GCS_CREDENTIALS_PATH:
            self.client = storage.Client.from_service_account_json(
                credentials_path or api_settings.GCS_CREDENTIALS_PATH
            )
        else:
            # 使用默认凭据（适用于GCP环境）
            self.client = storage.Client(
                project=api_settings.GCS_PROJECT_ID or None
            )
        
        try:
            self.bucket = self.client.bucket(self.bucket_name)
            print(f"✅ GCS连接成功: {self.bucket_name}")
        except GoogleCloudError as e:
            print(f"❌ GCS连接失败: {e}")
            raise
    
    def upload_file(
        self,
        local_path: Path,
        blob_name: str,
        content_type: str = "audio/mpeg",
        make_public: bool = True
    ) -> str:
        """
        上传文件到GCS
        
        Args:
            local_path: 本地文件路径
            blob_name: GCS中的对象名称（如 "podcasts/job-123/final.mp3"）
            content_type: MIME类型
            make_public: 是否设为公开访问
        
        Returns:
            文件的公开URL
        """
        if not local_path.exists():
            raise FileNotFoundError(f"文件不存在: {local_path}")
        
        # 创建blob对象
        blob = self.bucket.blob(blob_name)
        
        # 设置内容类型
        blob.content_type = content_type
        
        # 上传文件
        blob.upload_from_filename(str(local_path))
        
        # 设置为公开访问
        if make_public:
            blob.make_public()
        
        # 返回公开URL
        public_url = blob.public_url
        print(f"✅ 文件已上传: {blob_name} -> {public_url}")
        
        return public_url
    
    def upload_bytes(
        self,
        data: bytes,
        blob_name: str,
        content_type: str = "audio/mpeg",
        make_public: bool = True
    ) -> str:
        """
        直接上传字节数据到GCS
        
        Args:
            data: 二进制数据
            blob_name: GCS中的对象名称
            content_type: MIME类型
            make_public: 是否设为公开访问
        
        Returns:
            文件的公开URL
        """
        blob = self.bucket.blob(blob_name)
        blob.content_type = content_type
        
        blob.upload_from_string(data, content_type=content_type)
        
        if make_public:
            blob.make_public()
        
        return blob.public_url
    
    def delete_file(self, blob_name: str) -> bool:
        """
        删除GCS中的文件
        
        Args:
            blob_name: GCS中的对象名称
        
        Returns:
            是否删除成功
        """
        try:
            blob = self.bucket.blob(blob_name)
            blob.delete()
            print(f"✅ 文件已删除: {blob_name}")
            return True
        except GoogleCloudError as e:
            print(f"❌ 删除文件失败: {e}")
            return False
    
    def file_exists(self, blob_name: str) -> bool:
        """
        检查文件是否存在
        
        Args:
            blob_name: GCS中的对象名称
        
        Returns:
            文件是否存在
        """
        blob = self.bucket.blob(blob_name)
        return blob.exists()
    
    def get_signed_url(
        self,
        blob_name: str,
        expiration: int = 3600
    ) -> str:
        """
        生成签名URL（用于私有文件的临时访问）
        
        Args:
            blob_name: GCS中的对象名称
            expiration: 过期时间（秒）
        
        Returns:
            签名URL
        """
        blob = self.bucket.blob(blob_name)
        url = blob.generate_signed_url(
            expiration=expiration,
            method='GET'
        )
        return url


# 全局GCS客户端实例（懒加载）
_gcs_client: Optional[GCSClient] = None


def get_gcs_client() -> GCSClient:
    """
    获取GCS客户端单例
    
    Returns:
        GCS客户端实例
    """
    global _gcs_client
    
    if _gcs_client is None:
        _gcs_client = GCSClient()
    
    return _gcs_client
