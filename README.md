# m3notifybot

Distribuidor de notificaciones vía Telegram con **FastAPI**. Recibe peticiones HTTP de cualquier aplicación o script, las registra en SQLite (WAL) y las reenvía formateadas a tu chat de Telegram.

```text
Cualquier app / script  ──(POST /api/v1/notifications)──>  FastAPI  ──>  Telegram Bot  ──>  Tu chat de Telegram
```

---

## Inicio rápido (con Docker)

```bash
# 1. Clonar el repositorio
git clone <URL_REPOSITORIO>
cd m3notifybot

# 2. Configurar variables de entorno
cp .env.example .env
# Edita .env con tus credenciales

# 3. Levantar con Docker Compose
docker compose up -d --build
```

El servicio estará disponible en `http://localhost:8500`.

---

## Configuración (`.env`)

| Variable | Descripción | Obligatorio |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Token del bot proporcionado por [@BotFather](https://t.me/BotFather) | Sí |
| `TELEGRAM_CHAT_ID` | Tu ID de chat en Telegram | Sí |
| `NOTIFICATION_API_KEY` | Clave secreta para autenticar peticiones (`X-API-Key`) | Sí |
| `DATABASE_URL` | Ruta SQLite (por defecto `sqlite:///data/database.db`) | No |
| `HTTP_TIMEOUT_SECONDS` | Timeout de salida hacia Telegram en segundos (`10.0`) | No |
| `DEBUG` | Activa logs de depuración (`true`/`false`, por defecto `false`) | No |

---

## Uso de la API

### 1. Comprobar salud del servicio
```bash
curl http://localhost:8500/health
curl http://localhost:8500/ready
```

### 2. Enviar una notificación
```bash
curl -X POST http://localhost:8500/api/v1/notifications \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tu-clave-api" \
  -d '{
    "source": "mi-servidor",
    "title": "Backup completado",
    "message": "La copia de seguridad se ha realizado con éxito.",
    "severity": "success",
    "include_header": true,
    "message_html": false
  }'
```

Opciones de formato:
- `include_header` (bool, por defecto `true`): incluye título, origen y severidad en Telegram.
- `message_html` (bool, por defecto `false`): permite etiquetas HTML admitidas por Telegram en `message` (con respaldo automático a texto escapado si Telegram rechaza el marcado o se superan los 4096 caracteres).
- `template` y `template_data` (opcionales): permiten generar y enviar una tarjeta PNG personalizada vía `sendPhoto` (con respaldo automático a `message` si falla el renderizado).

### 3. Plantillas visuales de imagen
```bash
# Listar plantillas disponibles
curl -H "X-API-Key: tu-clave-api" http://localhost:8500/api/v1/images/templates

# Previsualizar una plantilla sin enviarla a Telegram
curl -X POST http://localhost:8500/api/v1/images/preview \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tu-clave-api" \
  -d '{"template": "opusdca_resumen", "template_data": {"modo": "REAL", "simbolo": "HYPE/USDC", "precio_actual": 40.0}}' \
  --output preview.png
```

| Severidad | Icono | Uso habitual |
|---|---|---|
| `info` | 🔵 | Mensajes y avisos informativos generales |
| `success` | 🟢 | Tareas completadas o estados correctos |
| `warning` | 🟠 | Advertencias y umbrales de alerta |
| `critical` | 🔴 | Errores graves o caídas de servicios |

> Documentación interactiva Swagger UI en `http://localhost:8500/docs`.

---

## Ejecución en local y pruebas (con `uv`)

```bash
# Instalar dependencias en el entorno local
uv pip install -r requirements.txt

# Iniciar servidor de desarrollo
uv run --python 3.15 --no-project uvicorn app.main:app --reload

# Ejecutar suite de pruebas (matriz dual Python 3.15 y 3.12)
uv run --python 3.15 --no-project pytest -v
uv run --python 3.12 --no-project pytest -v
```

---

## Estructura del proyecto

```text
m3notifybot/
├── app/
│   ├── api/
│   │   ├── health.py            # Endpoints GET /health y GET /ready
│   │   └── v1/
│   │       ├── images.py        # Catálogo y previsualización PNG de plantillas
│   │       └── notifications.py # Endpoint POST /api/v1/notifications
│   ├── core/
│   │   ├── config.py            # Configuración tipada con Pydantic Settings
│   │   ├── database.py          # Motor SQLite WAL y migración de índices
│   │   └── security.py          # Validación de cabecera X-API-Key
│   ├── models/                  # Modelo ORM SQLAlchemy
│   ├── schemas/                 # Esquemas Pydantic de entrada/salida
│   ├── services/
│   │   ├── images/              # Motor Pillow y plantillas por aplicación
│   │   └── telegram.py          # Cliente asíncrono para Telegram (sendMessage/sendPhoto)
│   └── utils/                   # Formateador HTML y control de longitud
├── tests/                       # Suite de pruebas aislada en memoria
├── compose.yml                  # Docker Compose con límite de recursos y healthcheck
├── Dockerfile                   # Imagen ARM64 sin privilegios con uv
└── requirements.txt             # Dependencias fijadas de producción
```
