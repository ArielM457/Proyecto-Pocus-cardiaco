# POCUS Backend - Sistema de Análisis Ecocardiográfico

## Descripción del Proyecto

Backend profesional en Python para análisis de imágenes ecocardiográficas POCUS (Point-of-Care Ultrasound) con integración de modelo predictivo e inteligencia artificial clínica mediante Azure OpenAI GPT-4o.

### Características Principales

- **Procesamiento de Imágenes**: Pipeline de visión computacional para extracción automática de métricas cardíacas
- **Mediciones Automatizadas**: Cálculo de EPSS, TAPSE, relación VD/VI y diámetro VI
- **Modelo Predictivo**: Inferencia de probabilidad de disfunción ventricular izquierda (DVI)
- **IA Clínica**: Generación de reportes estructurados usando Azure OpenAI GPT-4o
- **Almacenamiento Cloud**: Integración con Azure Blob Storage

---

## Requisitos del Sistema

| Requisito | Versión |
|-----------|---------|
| Python | 3.11+ |
| PostgreSQL | 14+ |
| Azure Account | Suscripción activa |

---

## Stack Tecnológico

- **API Framework**: FastAPI
- **Base de Datos**: PostgreSQL
- **ORM**: SQLAlchemy 2.0
- **Validación**: Pydantic v2
- **Visión Computacional**: OpenCV, NumPy
- **Machine Learning**: Scikit-learn (solo inferencia)
- **Cloud Storage**: Azure Blob Storage
- **IA Clínica**: Azure OpenAI GPT-4o

---

## Estructura del Proyecto

```
app/
├── main.py                          # Punto de entrada FastAPI
├── core/
│   ├── __init__.py
│   ├── config.py                   # Configuración centralizada
│   ├── database.py                 # Setup SQLAlchemy
│   └── security.py                 # Utilidades de seguridad
├── models/
│   ├── __init__.py
│   ├── patient.py                  # Modelo Patient (DB)
│   └── measurement.py              # Modelo Measurement (DB)
├── schemas/
│   ├── __init__.py
│   ├── patient_schema.py           # Schemas Pydantic Patient
│   └── measurement_schema.py       # Schemas Pydantic Measurement
├── services/
│   ├── __init__.py
│   ├── blob_service.py             # Operaciones Azure Blob
│   ├── image_processing_service.py # Pipeline CV
│   ├── measurement_service.py      # Cálculo de métricas
│   ├── model_inference_service.py  # Predicción ML
│   └── clinical_ai_service.py      # Integración GPT-4o
├── api/
│   ├── __init__.py
│   ├── routes_upload.py            # POST /upload-image
│   ├── routes_process.py           # POST /process-image
│   ├── routes_predict.py           # POST /predict
│   └── routes_report.py            # POST /generate-report
├── ml/
│   ├── __init__.py
│   ├── model.pkl                   # Modelo entrenado
│   └── scaler.pkl                  # Escalador de features
└── constants/
    ├── __init__.py
    └── prompts.py                   # System prompts

.env.example
requirements.txt
README.md
```

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone <repository-url>
cd pocus-backend
```

### 2. Crear entorno virtual

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# O en Windows:
venv\Scripts\activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

Copiar el archivo de ejemplo y completar con tus valores:

```bash
cp .env.example .env
```

Editar `.env` con los valores correspondientes:

```env
# Azure OpenAI
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/pocus_db

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=your_blob_connection_string
AZURE_STORAGE_CONTAINER=imagenes-pocus
```

---

## Migraciones de Base de Datos

### Opción 1: SQLAlchemy Alembic (Recomendado)

```bash
# Instalar Alembic
pip install alembic

# Inicializar Alembic
alembic init alembic

# Configurar alembic.ini con DATABASE_URL
# Crear migración
alembic revision --autogenerate -m "Initial migration"

# Ejecutar migraciones
alembic upgrade head
```

### Opción 2: Creación manual de tablas

```python
# En python REPL
from app.core.database import engine, Base
from app.models.patient import Patient
from app.models.measurement import Measurement

Base.metadata.create_all(bind=engine)
```

### Script SQL de referencia:

```sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS patients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nombre VARCHAR(100) NOT NULL,
    edad INTEGER NOT NULL CHECK (edad > 0 AND edad <= 150),
    sexo VARCHAR(20) NOT NULL CHECK (sexo IN ('Masculino', 'Femenino', 'Otro')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS measurements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    image_url VARCHAR(500) NOT NULL,
    epss_mm DOUBLE PRECISION,
    tapse_mm DOUBLE PRECISION,
    vd_vi_ratio DOUBLE PRECISION,
    vi_diameter_mm DOUBLE PRECISION,
    dvi_probability DOUBLE PRECISION,
    scale_factor DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_measurements_patient_id ON measurements(patient_id);
CREATE INDEX idx_measurements_created_at ON measurements(created_at);
```

---

## Ejecución del Servidor

### Desarrollo

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Producción

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Verificar que el servidor está corriendo

```bash
curl http://localhost:8000/health
```

---

## Documentación API

Una vez iniciado el servidor, acceder a:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Endpoints

### POST /upload-image

Sube una imagen POCUS a Azure Blob Storage.

**Request**:
```bash
curl -X POST "http://localhost:8000/upload-image" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@imagen_pocus.jpg"
```

**Response**:
```json
{
  "success": true,
  "image_url": "https://yourstorage.blob.core.windows.net/imagenes-pocus/abc123.jpg",
  "filename": "imagen_pocus.jpg"
}
```

---

### POST /process-image

Procesa una imagen y extrae las mediciones cardíacas.

**Request**:
```bash
curl -X POST "http://localhost:8000/process-image" \
  -H "Content-Type: application/json" \
  -d '{
    "image_url": "https://yourstorage.blob.core.windows.net/imagenes-pocus/abc123.jpg",
    "scale_mm": 10.0,
    "patient_id": "uuid-del-paciente"
  }'
```

**Response**:
```json
{
  "success": true,
  "measurements": {
    "epss_mm": 12.4,
    "tapse_mm": 15.2,
    "vd_vi_ratio": 0.9,
    "vi_diameter_mm": 52.1
  },
  "image_url": "https://..."
}
```

---

### POST /predict

Ejecuta el modelo predictivo para obtener probabilidad de DVI.

**Request**:
```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "uuid-del-paciente",
    "epss_mm": 12.4,
    "tapse_mm": 15.2,
    "vd_vi_ratio": 0.9,
    "vi_diameter_mm": 52.1
  }'
```

**Response**:
```json
{
  "success": true,
  "prediction": {
    "probability_dvi": 0.72,
    "threshold": 0.5,
    "classification": "high_risk"
  }
}
```

---

### POST /generate-report

Genera un reporte clínico estructurado usando GPT-4o.

**Request**:
```bash
curl -X POST "http://localhost:8000/generate-report" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "uuid-del-paciente",
    "template": "TEMPLATE_A"
  }'
```

**Response**:
```json
{
  "success": true,
  "report": {
    "datos_generales": "...",
    "mediciones_derivadas": "...",
    "interpretacion": "...",
    "probabilidad_dvi": "...",
    "estratificacion_riesgo": "...",
    "recomendaciones": "...",
    "nota_limitacion": "..."
  },
  "generated_at": "2024-01-15T10:30:00Z"
}
```

---

## Pipeline de Visión Computacional

### Flujo de procesamiento:

```
Imagen JPEG → Escala de grises → Filtro Gaussiano → 
Detección de bordes (Canny) → Identificación de contornos →
Cálculo de métricas (EPSS, TAPSE, VD/VI) → Conversión a mm
```

### Funciones principales:

| Función | Descripción |
|---------|-------------|
| `preprocess_image()` | Convierte a grayscale y aplica blur |
| `detect_edges()` | Detección de bordes Canny |
| `find_cardiac_contours()` | Identifica contornos cardíacos |
| `calculate_epss()` | Calcula EPSS (E-point septal separation) |
| `calculate_tapse()` | Calcula TAPSE (Tricuspid annular plane systolic excursion) |
| `calculate_vdvi_ratio()` | Calcula relación VD/VI |
| `convert_pixels_to_mm()` | Convierte píxeles a milímetros |

---

## Modelo Predictivo

### Entrada features:
- `epss_mm`: Separación septal punto E
- `tapse_mm`: Excursión sistólica del plano annular tricúspideo
- `vd_vi_ratio`: Relación ventrículo derecho/izquierdo

### Output:
- Probabilidad de disfunción ventricular izquierda (0-1)
- Clasificación: `high_risk` (≥0.5) o `low_risk` (<0.5)

### Cargar modelo:
```python
import joblib
model = joblib.load("app/ml/model.pkl")
scaler = joblib.load("app/ml/scaler.pkl")
```

---

## Integración Azure OpenAI

### Configuración requerida:

```env
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

### System Prompt:

El sistema usa un prompt clínico especializado que:
- Solo usa datos estructurados proporcionados
- No inventa información
- Proporciona estratificación de riesgo
- Genera recomendaciones prudentes
- Mantiene lenguaje médico profesional

---

## Logging

El sistema implementa logging estructurado para auditoría:

```python
import logging

logger = logging.getLogger("app")
logger.info("Imagen procesada exitosamente", extra={"patient_id": "...", "epss": 12.4})
```

---

## Manejo de Errores

Todos los endpoints manejan errores con `HTTPException`:

- **400**: Datos de entrada inválidos
- **404**: Recurso no encontrado
- **500**: Error interno del servidor
- **503**: Servicio externo no disponible

---

## Consideraciones de Seguridad

- ✅ Validación estricta con Pydantic
- ✅ Variables sensibles en archivo `.env`
- ✅ No hardcoding de claves
- ✅ Sanitización de inputs
- ✅ Logs de auditoría
- ✅ Sin texto libre hacia GPT (solo JSON estructurado)

---

## Preparado para Producción

El código está diseñado para:

- **Escalabilidad**: Arquitectura modular, lista para microservicios
- **Mantenibilidad**: Separación clara de responsabilidades
- **Testabilidad**: Inyección de dependencias
- **Monitoreo**: Logging estructurado
- **Type Safety**: Tipado fuerte con Python

---

## Licencia

Proyecto desarrollado para fines académicos - Tesis de Especialidad

---

## Autores

[Tu nombre/institución]

---

## Referencias

- FastAPI Documentation: https://fastapi.tiangolo.com/
- SQLAlchemy Documentation: https://docs.sqlalchemy.org/
- OpenCV Python: https://docs.opencv.org/
- Azure OpenAI: https://learn.microsoft.com/azure/cognitive-services/openai/
