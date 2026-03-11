# Vigilante_Storage

Servicio del ecosistema Vigilante encargado de recibir, almacenar, indexar y servir imágenes (como `frame_full`, `face_crop`, y `face_preview`) generadas por el sistema de reconocimiento.

Este servicio abstrae el almacenamiento físico, permitiendo servir URLs públicas consistentes para que sean consumidas por `Vigilante_UX`, sin acoplarse al sistema de archivos local de `Vigilante_Recognition`.

## Manual de uso

Para una guia operativa centrada en la subida y consulta de imagenes, revisar `MANUAL_USO_IMAGENES.md`.

## Arquitectura

El servicio está construido con **FastAPI** y **SQLAlchemy** (con conexión a una base de datos MySQL compartida). Utiliza un patrón de repositorio y un patrón de proveedor de almacenamiento que actualmente guarda en el sistema de archivos local (`LocalStorageProvider`), pero que está diseñado para soportar futuros proveedores compatibles con S3.

## Requisitos Previos

- Python 3.10+
- Servidor MySQL accesible (local o remoto).

## Instrucciones de Inicio sin Docker

1. **Clonar o entrar al repositorio:**
   ```bash
   cd Vigilante_Storage
   ```

2. **Crear y configurar la base de datos MySQL compartida:**
   Ejecuta el script SQL incluido para crear las tablas y las vistas de ayuda:
   ```bash
   mysql -u root -p < schema.sql
   ```
   *(Asegúrate de cambiar las credenciales y el host si tu base de datos no es local).*

3. **Configurar las variables de entorno:**
   Copia el archivo de ejemplo para iniciar tu configuración y módificalo según sea necesario (asegúrate de incluir tus credenciales MySQL).
   ```bash
   cp .env.example .env
   # Edita .env y ajusta MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST, etc.
   ```

4. **Ejecutar el script de inicio automático:**
   Tenemos un script preparado que crea un entorno virtual (venv), instala las dependencias de `requirements.txt` y lanza el servicio.
   ```bash
   chmod +x run.sh
   ./run.sh
   ```

5. **Verificar el servicio:**
   Puedes comprobar que el servicio está vivo y que conecta con la base de datos accediendo a:
   - `http://localhost:8000/health`
   - `http://localhost:8000/ready`

## Integración con Recognition

`Vigilante_Recognition` debe realizar una llamada POST por cada imagen generada:

**Endpoint:** `POST /api/v1/upload`

**Formato:** `multipart/form-data`

**Campos obligatorios:**
- `file`: Archivo binario de la imagen.
- `source_service`: ej. `"recognition_service_1"`
- `image_kind`: `"frame_full"`, `"face_crop"` o `"face_preview"`

**Campos opcionales (Metadata):**
- `camera_id` (int)
- `recognition_event_id` (int)
- `recognition_face_id` (int)
- `face_index` (int)

**Respuesta exitosa (Ejemplo):**
```json
{
  "id": 1,
  "bucket": "recognition-media",
  "object_key": "recognition/cameras/1/2026/03/11/event_100/frame_full.jpg",
  "content_type": "image/jpeg",
  "size_bytes": 102400,
  "public_url": "http://localhost:8000/media/recognition-media/recognition/cameras/1/2026/03/11/event_100/frame_full.jpg",
  "created_at": "2026-03-11T12:00:00"
}
```

Recognition tomará la `public_url` devuelta y la actualizará en la base de datos en campos como `recognition_event.frame_image_url`.

## Integración con UX

`Vigilante_UX` solo necesita leer las URLs públicas (`public_url`) que se han guardado en los registros del evento o cara. Todas las URL devueltas por Storage tendrán un formato similar a:
`/media/{bucket}/{object_key}`

Ejemplo:
`<img src="http://localhost:8000/media/recognition-media/recognition/cameras/22/2026/03/11/event_456/face_0_preview.jpg" alt="Preview"/>`

Adicionalmente, se pueden utilizar las vistas incluidas en `schema.sql` (como `view_event_main_image` o `view_face_preview`) desde UX o Recognition para consultar fácilmente cuál es la mejor URL disponible para un determinado evento o rostro.
