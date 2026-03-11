from fastapi import APIRouter, Depends, File, UploadFile, Form, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from typing import Optional
from sqlalchemy.orm import Session
import os

from src.database.session import get_db
from src.config.settings import settings
from src.storage.local_provider import LocalStorageProvider
from src.repositories.storage_repository import StorageRepository
from src.services.storage_service import StorageService
from src.models.storage_object import ImageKindEnum
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

router = APIRouter()

def get_storage_service(db: Session = Depends(get_db)) -> StorageService:
    provider = LocalStorageProvider()
    repository = StorageRepository(db)
    return StorageService(provider, repository)

@router.get("/health")
def health_check():
    return {"status": "ok", "service": "Vigilante_Storage"}

from sqlalchemy import text

@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        # Simple DB check
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Database not ready")

@router.post("/api/v1/upload")
def upload_image(
    file: UploadFile = File(...),
    source_service: str = Form(...),
    image_kind: ImageKindEnum = Form(...),
    camera_id: Optional[int] = Form(None),
    recognition_event_id: Optional[int] = Form(None),
    recognition_face_id: Optional[int] = Form(None),
    face_index: Optional[int] = Form(None),
    bucket: str = Form(settings.default_bucket),
    service: StorageService = Depends(get_storage_service)
):
    try:
        content_type = file.content_type or "application/octet-stream"

        # Determine size by seeking to end
        file.file.seek(0, os.SEEK_END)
        size_bytes = file.file.tell()
        file.file.seek(0) # Reset to beginning

        result = service.upload_image(
            file_obj=file.file,
            filename=file.filename,
            content_type=content_type,
            size_bytes=size_bytes,
            source_service=source_service,
            image_kind=image_kind,
            camera_id=camera_id,
            recognition_event_id=recognition_event_id,
            recognition_face_id=recognition_face_id,
            face_index=face_index,
            bucket=bucket
        )
        return result
    except ValueError as e:
        logger.error(f"Validation error during upload: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error during upload")

@router.get("/media/{bucket}/{object_key:path}")
def serve_image(
    bucket: str,
    object_key: str,
    service: StorageService = Depends(get_storage_service)
):
    try:
        file_path = service.get_object_path(bucket, object_key)

        if not file_path:
            raise HTTPException(status_code=404, detail="Object not found")

        # Get metadata for proper Content-Type if available
        metadata = service.get_object_metadata(bucket, object_key)
        media_type = metadata.content_type if metadata else "application/octet-stream"

        return FileResponse(file_path, media_type=media_type)

    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error serving object: {e}")
        raise HTTPException(status_code=500, detail="Internal server error serving object")
