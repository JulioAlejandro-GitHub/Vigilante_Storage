-- CREATE THE DATABASE IF IT DOES NOT EXIST (Assuming the DB is called vigilante)
CREATE DATABASE IF NOT EXISTS vigilante;
USE vigilante;

-- MAIN TABLE
CREATE TABLE IF NOT EXISTS storage_object (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  bucket VARCHAR(100) NOT NULL,
  object_key VARCHAR(500) NOT NULL,
  filename VARCHAR(255) NOT NULL,
  content_type VARCHAR(100) NOT NULL,
  size_bytes BIGINT NOT NULL,
  checksum_sha256 VARCHAR(64) NULL,
  public_url VARCHAR(500) NOT NULL,
  relative_url VARCHAR(500) NOT NULL,
  storage_backend VARCHAR(50) NOT NULL DEFAULT 'local',
  source_service VARCHAR(100) NOT NULL,
  image_kind ENUM('frame_full','face_crop','face_preview') NOT NULL,
  camera_id BIGINT NULL,
  recognition_event_id BIGINT NULL,
  recognition_face_id BIGINT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_bucket_object_key (bucket, object_key),
  KEY idx_recognition_event_id (recognition_event_id),
  KEY idx_recognition_face_id (recognition_face_id),
  KEY idx_camera_id (camera_id),
  KEY idx_image_kind (image_kind)
);

-- VIEW FOR UX: RESOLVING MAIN IMAGE PER RECOGNITION EVENT
CREATE OR REPLACE VIEW view_event_main_image AS
SELECT
    recognition_event_id,
    MAX(public_url) AS frame_image_url, -- Assuming one frame_full per event
    MAX(created_at) AS last_updated
FROM storage_object
WHERE image_kind = 'frame_full' AND recognition_event_id IS NOT NULL
GROUP BY recognition_event_id;

-- VIEW FOR UX: RESOLVING PREVIEW PER FACE
CREATE OR REPLACE VIEW view_face_preview AS
SELECT
    recognition_face_id,
    MAX(public_url) AS face_preview_url, -- Assuming one face_preview per face
    MAX(created_at) AS last_updated
FROM storage_object
WHERE image_kind = 'face_preview' AND recognition_face_id IS NOT NULL
GROUP BY recognition_face_id;

-- VIEW FOR RECOGNITION/UX: RESOLVING CROP PER FACE
CREATE OR REPLACE VIEW view_face_crop AS
SELECT
    recognition_face_id,
    MAX(public_url) AS face_image_url, -- Assuming one face_crop per face
    MAX(created_at) AS last_updated
FROM storage_object
WHERE image_kind = 'face_crop' AND recognition_face_id IS NOT NULL
GROUP BY recognition_face_id;
