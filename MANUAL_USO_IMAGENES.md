# Manual de uso: subida y consulta de imagenes

## 1. Objetivo

Este servicio recibe imagenes por HTTP, las guarda en disco, registra su metadata en MySQL y expone una URL publica para consultarlas despues.

El flujo real implementado hoy es:

1. Un cliente envia una imagen a `POST /api/v1/upload`.
2. El servicio valida tipo MIME y tamano.
3. La imagen se guarda en `STORAGE_ROOT/{bucket}/{object_key}`.
4. La metadata se persiste en la tabla `storage_object`.
5. La respuesta devuelve `bucket`, `object_key` y `public_url`.
6. La imagen puede consultarse por HTTP con `GET /media/{bucket}/{object_key}` o por SQL usando `storage_object` y las vistas del esquema.

## 2. Componentes relevantes del codigo

- API HTTP: `src/api/routes.py`
- Logica de negocio: `src/services/storage_service.py`
- Almacenamiento local: `src/storage/local_provider.py`
- Modelo de datos: `src/models/storage_object.py`
- Consultas a base de datos: `src/repositories/storage_repository.py`
- Configuracion: `src/config/settings.py`
- Esquema SQL: `schema.sql`

## 3. Requisitos previos

- Python 3.10 o superior
- MySQL accesible desde la maquina donde corre el servicio
- Un directorio escribible para `STORAGE_ROOT`

## 4. Configuracion

El servicio usa variables de entorno cargadas desde `.env`.

Variables importantes:

- `APP_HOST`: host de FastAPI
- `APP_PORT`: puerto de FastAPI
- `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DB`, `MYSQL_USER`, `MYSQL_PASSWORD`: conexion a MySQL
- `STORAGE_ROOT`: carpeta fisica donde se escriben las imagenes
- `STORAGE_PUBLIC_BASE_URL`: base usada para construir `public_url`
- `DEFAULT_BUCKET`: bucket por defecto si no se envia uno en el formulario
- `MAX_UPLOAD_SIZE_MB`: tamano maximo por archivo
- `ALLOWED_IMAGE_TYPES`: MIME types permitidos
- `ENABLE_PUBLIC_READ`: habilita o bloquea `GET /media/...`

Valores actuales del ejemplo:

```env
APP_HOST=0.0.0.0
APP_PORT=8000
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DB=Vigilante_2
MYSQL_USER=root
MYSQL_PASSWORD=rootroot
STORAGE_ROOT=./storage_data
STORAGE_PUBLIC_BASE_URL=http://localhost:8000/media
DEFAULT_BUCKET=recognition-media
MAX_UPLOAD_SIZE_MB=10
ALLOWED_IMAGE_TYPES=image/jpeg,image/png,image/webp
ENABLE_PUBLIC_READ=true
```

Importante:

- `schema.sql` crea y usa la base `vigilante`.
- `.env.example` y `.env` apuntan a `Vigilante_2`.
- Antes de iniciar, hay que unificar ambos valores. La opcion mas simple es editar `MYSQL_DB` o adaptar `schema.sql` para que cree la misma base configurada.

## 5. Puesta en marcha

### Opcion A: script incluido

```bash
chmod +x run.sh
./run.sh
```

El script:

1. crea `venv` si no existe
2. instala dependencias
3. verifica que exista `.env`
4. crea `storage_data`
5. inicia FastAPI

### Opcion B: inicio manual

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m src.main
```

## 6. Verificaciones iniciales

Servicio vivo:

```bash
curl http://localhost:8000/health
```

Respuesta esperada:

```json
{"status":"ok","service":"Vigilante_Storage"}
```

Servicio listo y base conectada:

```bash
curl http://localhost:8000/ready
```

Si MySQL no esta disponible, este endpoint responde `503`.

Ademas, FastAPI expone documentacion interactiva en:

- `http://localhost:8000/docs`
- `http://localhost:8000/openapi.json`

## 7. Tipos de imagen soportados

El campo `image_kind` acepta solo estos valores:

- `frame_full`
- `face_crop`
- `face_preview`

Tipos MIME permitidos por defecto:

- `image/jpeg`
- `image/png`
- `image/webp`

Tamano maximo por defecto:

- `10 MB`

## 8. Como se construye la ruta interna

El servicio genera `object_key` automaticamente con este patron:

```text
recognition/cameras/{camera_id}/{YYYY}/{MM}/{DD}/event_{recognition_event_id}/{archivo}
```

Nombre de archivo segun `image_kind`:

- `frame_full` -> `frame_full.{ext}`
- `face_crop` -> `face_{face_index}.{ext}`
- `face_preview` -> `face_{face_index}_preview.{ext}`

Detalles importantes:

- La fecha usada en la ruta es la fecha UTC del momento de la subida, no la fecha del evento.
- Si no se envia `camera_id`, el valor usado en la ruta es `0`.
- Si no se envia `recognition_event_id`, el valor usado en la ruta es `0`.
- Si no se envia `face_index` para `face_crop` o `face_preview`, el valor usado es `0`.
- `recognition_face_id` se guarda en base de datos, pero no forma parte del path del archivo.

## 9. Subir imagenes

### Endpoint

`POST /api/v1/upload`

### Content-Type

`multipart/form-data`

### Campos del formulario

Obligatorios:

- `file`: archivo binario
- `source_service`: nombre del sistema emisor
- `image_kind`: `frame_full`, `face_crop` o `face_preview`

Opcionales:

- `camera_id`
- `recognition_event_id`
- `recognition_face_id`
- `face_index`
- `bucket`

### Ejemplo: subir un `frame_full`

```bash
curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@/ruta/frame.jpg;type=image/jpeg" \
  -F "source_service=Vigilante_Recognition" \
  -F "image_kind=frame_full" \
  -F "camera_id=22" \
  -F "recognition_event_id=456" \
  -F "bucket=recognition-media"
```

### Ejemplo: subir un `face_crop`

```bash
curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@/ruta/face_crop.png;type=image/png" \
  -F "source_service=Vigilante_Recognition" \
  -F "image_kind=face_crop" \
  -F "camera_id=22" \
  -F "recognition_event_id=456" \
  -F "recognition_face_id=9001" \
  -F "face_index=0"
```

### Ejemplo: subir un `face_preview`

```bash
curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@/ruta/face_preview.webp;type=image/webp" \
  -F "source_service=Vigilante_Recognition" \
  -F "image_kind=face_preview" \
  -F "camera_id=22" \
  -F "recognition_event_id=456" \
  -F "recognition_face_id=9001" \
  -F "face_index=0"
```

### Respuesta exitosa

```json
{
  "id": 1,
  "bucket": "recognition-media",
  "object_key": "recognition/cameras/22/2026/03/11/event_456/frame_full.jpg",
  "content_type": "image/jpeg",
  "size_bytes": 102400,
  "public_url": "http://localhost:8000/media/recognition-media/recognition/cameras/22/2026/03/11/event_456/frame_full.jpg",
  "created_at": "2026-03-11T12:00:00"
}
```

## 10. Consultar imagenes por HTTP

La forma mas simple de consultar una imagen es usar la `public_url` devuelta por el upload.

Ejemplo:

```bash
curl -O "http://localhost:8000/media/recognition-media/recognition/cameras/22/2026/03/11/event_456/frame_full.jpg"
```

Tambien puede usarse en HTML:

```html
<img src="http://localhost:8000/media/recognition-media/recognition/cameras/22/2026/03/11/event_456/face_0_preview.jpg" alt="face preview">
```

Condiciones para que funcione:

- `ENABLE_PUBLIC_READ=true`
- el archivo debe existir en disco
- el `bucket` y `object_key` deben coincidir exactamente

Errores esperables:

- `403`: lectura publica deshabilitada
- `404`: no existe el archivo
- `500`: error interno del servicio

## 11. Consultar imagenes por base de datos

Hoy no existe un endpoint API para listar por evento o por rostro. Esa consulta se hace por SQL.

### Consultar todas las imagenes de un evento

```sql
SELECT
  id,
  bucket,
  object_key,
  image_kind,
  public_url,
  recognition_event_id,
  recognition_face_id,
  created_at
FROM storage_object
WHERE recognition_event_id = 456
ORDER BY created_at DESC;
```

### Consultar todas las imagenes de un rostro

```sql
SELECT
  id,
  bucket,
  object_key,
  image_kind,
  public_url,
  recognition_face_id,
  created_at
FROM storage_object
WHERE recognition_face_id = 9001
ORDER BY created_at DESC;
```

### Obtener la imagen principal del evento

```sql
SELECT *
FROM view_event_main_image
WHERE recognition_event_id = 456;
```

### Obtener el preview de un rostro

```sql
SELECT *
FROM view_face_preview
WHERE recognition_face_id = 9001;
```

### Obtener el crop de un rostro

```sql
SELECT *
FROM view_face_crop
WHERE recognition_face_id = 9001;
```

## 12. Ubicacion fisica en disco

Si `STORAGE_ROOT=./storage_data`, un upload como el ejemplo anterior se guarda en una ruta similar a esta:

```text
storage_data/recognition-media/recognition/cameras/22/2026/03/11/event_456/frame_full.jpg
```

La carpeta exacta depende de:

- `STORAGE_ROOT`
- `bucket`
- `camera_id`
- fecha UTC del upload
- `recognition_event_id`
- `image_kind`
- extension deducida desde el MIME type

## 13. Comportamientos importantes del servicio

- Si se sube otra imagen con el mismo `bucket` y el mismo `object_key`, el archivo en disco se sobrescribe.
- Ese caso ocurre cuando coinciden fecha UTC, `camera_id`, `recognition_event_id`, `image_kind` y, si aplica, `face_index`.
- En una sobreescritura se actualizan `filename`, `content_type` y `size_bytes`, pero la fila existente conserva el mismo `id`.
- No hay autenticacion ni autorizacion en los endpoints actuales.
- El servicio sirve archivos desde almacenamiento local; no hay proveedor S3 implementado todavia.
- La extension del archivo se infiere principalmente desde `content_type`.

## 14. Flujo recomendado para integracion

### Desde Recognition

1. Generar la imagen.
2. Enviarla a `POST /api/v1/upload`.
3. Guardar la `public_url` retornada en la entidad de negocio correspondiente.

### Desde UX

1. Leer `public_url` desde la tabla de negocio o desde las vistas SQL.
2. Renderizar esa URL directamente en la interfaz.

## 15. Problemas comunes

### Upload devuelve `400`

Revisar:

- `image_kind` invalido
- MIME type no permitido
- archivo supera `MAX_UPLOAD_SIZE_MB`

### Upload devuelve `500`

Revisar:

- credenciales MySQL
- tabla `storage_object` inexistente
- permisos de escritura en `STORAGE_ROOT`

### La URL publica no abre la imagen

Revisar:

- `ENABLE_PUBLIC_READ=true`
- `STORAGE_PUBLIC_BASE_URL` correcto
- existencia real del archivo en disco
- que el `bucket` y el `object_key` de la URL correspondan al registro persistido

## 16. Resumen operativo

Para subir imagenes, usar `POST /api/v1/upload` con `multipart/form-data`.

Para consultarlas, usar una de estas dos vias:

1. `public_url` o `GET /media/{bucket}/{object_key}`
2. SQL sobre `storage_object`, `view_event_main_image`, `view_face_preview` y `view_face_crop`
