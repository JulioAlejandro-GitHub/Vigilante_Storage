import mimetypes
from typing import BinaryIO, Optional, Dict, Any
import hashlib
from datetime import datetime

from src.storage.provider import StorageProvider
from src.repositories.storage_repository import StorageRepository
from src.models.storage_object import StorageObject, ImageKindEnum
from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class StorageService:
    def __init__(self, provider: StorageProvider, repository: StorageRepository):
        self.provider = provider
        self.repository = repository

    def _generate_object_key(
        self,
        camera_id: int,
        event_id: int,
        image_kind: str,
        face_index: Optional[int] = None,
        extension: str = "jpg"
    ) -> str:
        now = datetime.utcnow()
        year = now.strftime("%Y")
        month = now.strftime("%m")
        day = now.strftime("%d")

        base_path = f"recognition/cameras/{camera_id}/{year}/{month}/{day}/event_{event_id}"

        if image_kind == ImageKindEnum.frame_full:
            filename = f"frame_full.{extension}"
        elif image_kind == ImageKindEnum.face_crop:
            face_idx = face_index if face_index is not None else 0
            filename = f"face_{face_idx}.{extension}"
        elif image_kind == ImageKindEnum.face_preview:
            face_idx = face_index if face_index is not None else 0
            filename = f"face_{face_idx}_preview.{extension}"
        else:
            filename = f"unknown_{now.timestamp()}.{extension}"

        return f"{base_path}/{filename}"

    def upload_image(
        self,
        file_obj: BinaryIO,
        filename: str,
        content_type: str,
        size_bytes: int,
        source_service: str,
        image_kind: ImageKindEnum,
        camera_id: Optional[int] = None,
        recognition_event_id: Optional[int] = None,
        recognition_face_id: Optional[int] = None,
        face_index: Optional[int] = None,
        bucket: str = settings.default_bucket
    ) -> Dict[str, Any]:
        """
        Processes an image upload:
        1. Validates file type and size.
        2. Generates an object key.
        3. Saves to storage provider.
        4. Saves metadata to database.
        5. Returns details.
        """
        # Validations
        if content_type not in settings.allowed_mime_types:
            raise ValueError(f"Content type {content_type} not allowed.")

        max_bytes = settings.max_upload_size_mb * 1024 * 1024
        if size_bytes > max_bytes:
            raise ValueError(f"File size {size_bytes} exceeds limit of {max_bytes} bytes.")

        # Determine extension from content type or filename
        ext = mimetypes.guess_extension(content_type)
        if not ext:
            ext = "." + filename.split(".")[-1] if "." in filename else ".jpg"
        ext = ext.lstrip(".")

        # Generate Object Key
        object_key = self._generate_object_key(
            camera_id=camera_id or 0,
            event_id=recognition_event_id or 0,
            image_kind=image_kind,
            face_index=face_index,
            extension=ext
        )

        # Check if already exists in DB
        existing = self.repository.get_by_bucket_and_key(bucket, object_key)
        if existing:
            # We will overwrite the file but keep the DB record (just update it)
            logger.warning(f"Object {object_key} already exists in bucket {bucket}. Overwriting.")

        # Save to Provider
        relative_url = self.provider.save(bucket, object_key, file_obj, content_type)
        public_url = f"{settings.storage_public_base_url.rstrip('/')}/{bucket}/{object_key}"

        # DB Record creation
        if existing:
            existing.size_bytes = size_bytes
            existing.filename = filename
            existing.content_type = content_type
            storage_obj = self.repository.create(existing) # actually does update if session merged

            return {
                "id": storage_obj.id,
                "bucket": storage_obj.bucket,
                "object_key": storage_obj.object_key,
                "content_type": storage_obj.content_type,
                "size_bytes": storage_obj.size_bytes,
                "public_url": storage_obj.public_url,
                "created_at": storage_obj.created_at
            }
        else:
            storage_obj = StorageObject(
                bucket=bucket,
                object_key=object_key,
                filename=filename,
                content_type=content_type,
                size_bytes=size_bytes,
                public_url=public_url,
                relative_url=relative_url,
                storage_backend=self.provider.provider_name,
                source_service=source_service,
                image_kind=image_kind,
                camera_id=camera_id,
                recognition_event_id=recognition_event_id,
                recognition_face_id=recognition_face_id
            )
            storage_obj = self.repository.create(storage_obj)

            return {
                "id": storage_obj.id,
                "bucket": storage_obj.bucket,
                "object_key": storage_obj.object_key,
                "content_type": storage_obj.content_type,
                "size_bytes": storage_obj.size_bytes,
                "public_url": storage_obj.public_url,
                "created_at": storage_obj.created_at
            }

    def get_object_path(self, bucket: str, object_key: str) -> Optional[str]:
        """
        Gets the absolute path for an object to be served by the web framework.
        """
        # Logically we should also check the DB first, but for direct HTTP serving
        # we can just query the provider directly for performance if public read is enabled.
        if not settings.enable_public_read:
            raise PermissionError("Public read is disabled.")

        return self.provider.get(bucket, object_key)

    def get_object_metadata(self, bucket: str, object_key: str) -> Optional[StorageObject]:
        """
        Retrieves metadata from the database for a specific object.
        """
        return self.repository.get_by_bucket_and_key(bucket, object_key)
