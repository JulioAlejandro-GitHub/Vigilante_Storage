from sqlalchemy import Column, Integer, BigInteger, String, DateTime, Enum, UniqueConstraint
from sqlalchemy.sql import func
from src.database.session import Base
import enum

class ImageKindEnum(str, enum.Enum):
    frame_full = 'frame_full'
    face_crop = 'face_crop'
    face_preview = 'face_preview'

class StorageObject(Base):
    __tablename__ = 'storage_object'

    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    bucket = Column(String(100), nullable=False)
    object_key = Column(String(500), nullable=False)
    filename = Column(String(255), nullable=False)
    content_type = Column(String(100), nullable=False)
    size_bytes = Column(BigInteger, nullable=False)
    checksum_sha256 = Column(String(64), nullable=True)
    public_url = Column(String(500), nullable=False)
    relative_url = Column(String(500), nullable=False)
    storage_backend = Column(String(50), nullable=False, default='local')
    source_service = Column(String(100), nullable=False)
    image_kind = Column(Enum(ImageKindEnum), nullable=False)

    camera_id = Column(BigInteger, nullable=True, index=True)
    recognition_event_id = Column(BigInteger, nullable=True, index=True)
    recognition_face_id = Column(BigInteger, nullable=True, index=True)

    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint('bucket', 'object_key', name='uk_bucket_object_key'),
    )
