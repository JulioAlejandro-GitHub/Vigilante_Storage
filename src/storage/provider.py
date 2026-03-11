from abc import ABC, abstractmethod
from typing import BinaryIO, Optional

class StorageProvider(ABC):
    @abstractmethod
    def save(self, bucket: str, object_key: str, content: BinaryIO, content_type: str) -> str:
        """
        Saves an object to storage and returns its relative URI/path.
        """
        pass

    @abstractmethod
    def get(self, bucket: str, object_key: str) -> Optional[str]:
        """
        Returns the absolute local path to the object, or None if it doesn't exist.
        For future S3 providers, this might return a presigned URL or download the file temporarily.
        """
        pass

    @abstractmethod
    def delete(self, bucket: str, object_key: str) -> bool:
        """
        Deletes the object. Returns True if deleted, False otherwise.
        """
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """
        Returns the name of the provider (e.g. 'local', 's3')
        """
        pass
