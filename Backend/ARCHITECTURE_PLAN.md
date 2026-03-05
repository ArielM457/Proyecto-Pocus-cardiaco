# Arquitectura Backend POCUS - Plan de Implementación

## 1. Resumen del Proyecto

Sistema de análisis ecocardiográfico POCUS con:
- Procesamiento de imágenes médicas
- Extracción automatizada de mediciones cardíacas
- Modelo predictivo de disfunción ventricular izquierda
- Generación de reportes clínicos via Azure OpenAI GPT-4o

## 2. Stack Tecnológico

| Componente | Tecnología |
|------------|-------------|
| Framework API | FastAPI |
| Base de Datos | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Validación | Pydantic v2 |
| Visión Computacional | OpenCV, NumPy |
| ML Inference | Scikit-learn (joblib) |
| Cloud Storage | Azure Blob Storage |
| IA Clínica | Azure OpenAI GPT-4o |

## 3. Estructura de Carpetas

```
app/
├── main.py                          # Entry point FastAPI
├── core/
│   ├── __init__.py
│   ├── config.py                    # Configuración .env
│   ├── database.py                  # SQLAlchemy setup
│   └── security.py                  # Security utilities
├── models/
│   ├── __init__.py
│   ├── patient.py                   # SQLAlchemy Patient model
│   └── measurement.py               # SQLAlchemy Measurement model
├── schemas/
│   ├── __init__.py
│   ├── patient_schema.py            # Pydantic Patient schemas
│   └── measurement_schema.py        # Pydantic Measurement schemas
├── services/
│   ├── __init__.py
│   ├── blob_service.py              # Azure Blob operations
│   ├── image_processing_service.py  # CV pipeline
│   ├── measurement_service.py       # EPSS, TAPSE, VD/VI
│   ├── model_inference_service.py   # ML prediction
│   └── clinical_ai_service.py       # GPT-4o integration
├── api/
│   ├── __init__.py
│   ├── routes_upload.py             # POST /upload-image
│   ├── routes_process.py            # POST /process-image
│   ├── routes_predict.py            # POST /predict
│   └── routes_report.py             # POST /generate-report
├── ml/
│   ├── __init__.py
│   ├── model.pkl                    # Trained model (placeholder)
│   └── scaler.pkl                   # Feature scaler (placeholder)
└── constants/
    ├── __init__.py
    └── prompts.py                   # System prompts

.env
.env.example
requirements.txt
README.md
```

## 4. Diagrama de Flujo

```mermaid
graph TD
    A[Usuario] -->|POST /upload-image| B[FastAPI]
    B -->|Save to| C[Azure Blob]
    C -->|Return URL| A
    
    A -->|POST /process-image| B
    B -->|CV Pipeline| D[OpenCV Processing]
    D -->|Extract| E[Mediciones: EPSS, TAPSE, VD/VI]
    E -->|Save to DB| F[PostgreSQL]
    F -->|Return JSON| A
    
    A -->|POST /predict| B
    B -->|Load| G[model.pkl]
    G -->|Inference| H[Probabilidad DVI]
    H -->|Return JSON| A
    
    A -->|POST /generate-report| B
    B -->|Send structured JSON| I[Azure GPT-4o]
    I -->|Generate Report| J[Clinical Report]
    J -->|Return JSON| A
```

## 5. Modelos de Base de Datos

### Tabla: patients
| Campo | Tipo | Constraints |
|-------|------|-------------|
| id | UUID | PK |
| nombre | VARCHAR(100) | NOT NULL |
| edad | INTEGER | NOT NULL |
| sexo | VARCHAR(20) | NOT NULL |
| created_at | TIMESTAMP | DEFAULT NOW() |
| updated_at | TIMESTAMP | DEFAULT NOW() |

### Tabla: measurements
| Campo | Tipo | Constraints |
|-------|------|-------------|
| id | UUID | PK |
| patient_id | UUID | FK -> patients.id |
| image_url | VARCHAR(500) | NOT NULL |
| epss_mm | FLOAT | NULLABLE |
| tapse_mm | FLOAT | NULLABLE |
| vd_vi_ratio | FLOAT | NULLABLE |
| vi_diameter_mm | FLOAT | NULLABLE |
| dvi_probability | FLOAT | NULLABLE |
| scale_factor | FLOAT | NOT NULL |
| created_at | TIMESTAMP | DEFAULT NOW() |

## 6. Endpoints API

### POST /upload-image
- **Input**: multipart/form-data (image file)
- **Output**: `{ "image_url": "https://...", "success": true }`
- **Errores**: 400 (invalid file), 500 (Azure error)

### POST /process-image
- **Input**: `{ "image_url": "...", "scale_mm": 10.0 }`
- **Output**: `{ "measurements": { "epss_mm": 12.4, "tapse_mm": 15.2, ... } }`
- **Errores**: 400 (invalid URL), 500 (processing error)

### POST /predict
- **Input**: `{ "patient_id": "uuid", "epss_mm": 12.4, "tapse_mm": 15.2, "vd_vi_ratio": 0.9 }`
- **Output**: `{ "probability_dvi": 0.72, "threshold": 0.5, "classification": "high_risk" }`

### POST /generate-report
- **Input**: `{ "patient_id": "uuid", "template": "TEMPLATE_A" }`
- **Output**: `{ "report": "...", "generated_at": "..." }`

## 7. Pipeline de Visión Computacional

```mermaid
graph LR
    A[Image JPEG] -->|cv2.imread| B[Grayscale]
    B -->|cv2.GaussianBlur| C[Blurred]
    C -->|cv2.Canny| D[Edges]
    D -->|cv2.findContours| E[Contours]
    E -->|Filter| F[Cardiac Structures]
    F -->|calculate_epss| G[EPSS Value]
    F -->|calculate_tapse| H[TAPSE Value]
    F -->|calculate_vdvi| I[VD/VI Ratio]
```

### Funciones requeridas:
1. `preprocess_image(image_path)` - grayscale + gaussian
2. `detect_edges(image)` - Canny edge detection
3. `find_cardiac_contours(edges)` - contour detection
4. `calculate_epss(contours, scale)` - EPSS calculation
5. `calculate_tapse(contours, scale)` - TAPSE calculation
6. `calculate_vdvi_ratio(contours, scale)` - VD/VI ratio
7. `convert_pixels_to_mm(pixels, scale_pixels, scale_mm)` - unit conversion

## 8. Integración Azure OpenAI

### Variables de entorno requeridas:
```python
AZURE_OPENAI_API_KEY
AZURE_OPENAI_ENDPOINT
AZURE_OPENAI_DEPLOYMENT
AZURE_OPENAI_API_VERSION
```

### System Prompt (constante):
```
Eres un asistente clínico especializado en ecocardiografía POCUS...

[Ver prompt completo en constants/prompts.py]
```

### Parámetros:
- Temperature: 0.2
- Max tokens: 2000
- No user自由度 - solo JSON estructurado

## 9. Modelo ML (Solo Inferencia)

### Entrada:
```python
X = [epss_mm, tapse_mm, vd_vi_ratio]
```

### Salida:
```python
probability = model.predict_proba(X)[0][1]  # float 0-1
classification = "high_risk" if probability >= 0.5 else "low_risk"
```

## 10. Consideraciones de Seguridad

- Validación Pydantic estricta
- No texto libre hacia GPT
- Logs de auditoría
- Variables en .env (nunca hardcoded)
- Sanitización de inputs

## 11. Plan de Ejecución

1. Crear estructura de directorios
2. Implementar core/config.py y database.py
3. Implementar modelos SQLAlchemy
4. Implementar schemas Pydantic
5. Implementar servicios (Blob, CV, ML, AI)
6. Implementar rutas API
7. Crear main.py
8. Configurar requirements.txt
9. Crear documentación

## 12. Dependencias Python

```
fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy==2.0.25
psycopg2-binary==2.9.9
pydantic==2.5.3
pydantic-settings==2.1.0
python-dotenv==1.0.0
opencv-python==4.9.0.80
numpy==1.26.3
scikit-learn==1.4.0
joblib==1.3.2
azure-storage-blob==12.19.0
openai==1.10.0
python-multipart==0.0.6
httpx==0.26.0
```

## 13. Criterios de Calidad

- Tipado fuerte (Python type hints)
- Pydantic validation en todos los inputs
- HTTPException con códigos apropiados
- Logging estructurado
- Código documentado
- Separación clara de responsabilidades
- Preparado para microservicios
