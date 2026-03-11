from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import os

class Settings(BaseSettings):
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_db: str = "vigilante"
    mysql_user: str = "root"
    mysql_password: str = ""

    storage_root: str = "storage_data"
    storage_public_base_url: str = "/media"
    default_bucket: str = "recognition-media"
    max_upload_size_mb: int = 10
    allowed_image_types: str = "image/jpeg,image/png,image/webp"
    enable_public_read: bool = True

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )

    @property
    def database_url(self) -> str:
        return f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}"

    @property
    def allowed_mime_types(self) -> List[str]:
        return [t.strip() for t in self.allowed_image_types.split(",")]

settings = Settings()
