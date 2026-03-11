import os
import shutil
from typing import BinaryIO, Optional
from pathlib import Path
from src.storage.provider import StorageProvider
from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class LocalStorageProvider(StorageProvider):
    def __init__(self, root_path: str = None):
        self.root_path = Path(root_path or settings.storage_root).resolve()

        # Ensure root directory exists
        self.root_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized LocalStorageProvider at {self.root_path}")

    @property
    def provider_name(self) -> str:
        return "local"

    def _get_safe_path(self, bucket: str, object_key: str) -> Path:
        """
        Prevents path traversal and returns a safe absolute path to the object.
        """
        # Ensure bucket and object_key don't contain absolute paths or relative traversal
        safe_bucket = os.path.normpath(bucket.lstrip('/'))
        safe_key = os.path.normpath(object_key.lstrip('/'))

        target_path = (self.root_path / safe_bucket / safe_key).resolve()

        # Security check: ensure target path is within root_path
        if not target_path.is_relative_to(self.root_path):
            logger.error(f"Path traversal attempt blocked for bucket={bucket}, key={object_key}")
            raise ValueError("Invalid bucket or object key. Path traversal detected.")

        return target_path

    def save(self, bucket: str, object_key: str, content: BinaryIO, content_type: str) -> str:
        target_path = self._get_safe_path(bucket, object_key)

        # Create parent directories if they don't exist
        target_path.parent.mkdir(parents=True, exist_ok=True)

        logger.debug(f"Saving object to {target_path}")
        try:
            with open(target_path, "wb") as f:
                # Copying file-like object directly
                shutil.copyfileobj(content, f)
            return f"{bucket}/{object_key}"
        except Exception as e:
            logger.error(f"Failed to save object {object_key} to bucket {bucket}: {str(e)}")
            raise

    def get(self, bucket: str, object_key: str) -> Optional[str]:
        target_path = self._get_safe_path(bucket, object_key)
        if target_path.exists() and target_path.is_file():
            return str(target_path)
        logger.warning(f"Object not found: {object_key} in bucket {bucket}")
        return None

    def delete(self, bucket: str, object_key: str) -> bool:
        target_path = self._get_safe_path(bucket, object_key)
        if target_path.exists() and target_path.is_file():
            try:
                target_path.unlink()
                logger.info(f"Deleted object {object_key} from bucket {bucket}")
                return True
            except Exception as e:
                logger.error(f"Failed to delete object {object_key} from bucket {bucket}: {str(e)}")
                return False
        return False
