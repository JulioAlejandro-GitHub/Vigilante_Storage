from sqlalchemy.orm import Session
from src.models.storage_object import StorageObject
from typing import Optional, List

class StorageRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, storage_object: StorageObject) -> StorageObject:
        self.db.add(storage_object)
        self.db.commit()
        self.db.refresh(storage_object)
        return storage_object

    def get_by_bucket_and_key(self, bucket: str, object_key: str) -> Optional[StorageObject]:
        return self.db.query(StorageObject).filter(
            StorageObject.bucket == bucket,
            StorageObject.object_key == object_key
        ).first()

    def delete(self, bucket: str, object_key: str) -> bool:
        obj = self.get_by_bucket_and_key(bucket, object_key)
        if obj:
            self.db.delete(obj)
            self.db.commit()
            return True
        return False

    def list_by_event(self, event_id: int) -> List[StorageObject]:
        return self.db.query(StorageObject).filter(
            StorageObject.recognition_event_id == event_id
        ).all()

    def list_by_face(self, face_id: int) -> List[StorageObject]:
        return self.db.query(StorageObject).filter(
            StorageObject.recognition_face_id == face_id
        ).all()
