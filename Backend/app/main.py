"""
POCUS Backend - Punto de entrada de la aplicación FastAPI.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends, HTTPException  
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session 
from pydantic import BaseModel

from app.core.config import settings
from app.core.database import init_db, get_db  
from app.api import upload_router, process_router, predict_router, report_router, chat_router

# Configurar logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager para inicialización y limpieza.
    """
    # Inicialización al startup
    logger.info("Iniciando aplicación POCUS Backend...")
    
    # Inicializar base de datos
    try:
        init_db()
        logger.info("Base de datos inicializada")
    except Exception as e:
        logger.warning(f"No se pudo inicializar la base de datos: {e}")
    
    logger.info("Aplicación iniciada exitosamente")
    
    yield
    
    # Limpieza al shutdown
    logger.info("Cerrando aplicación POCUS Backend...")


# Crear aplicación FastAPI
app = FastAPI(
    title="POCUS Backend - Sistema de Análisis Ecocardiográfico",
    description="""
    Backend profesional para análisis de imágenes ecocardiográficas POCUS.
    
    Características:
    - Procesamiento de imágenes médicas con visión computacional
    - Extracción automática de métricas cardíacas (EPSS, TAPSE, VD/VI)
    - Modelo predictivo de disfunción ventricular izquierda
    - Generación de reportes clínicos con Azure OpenAI GPT-4o
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar orígenes permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Manejador global de excepciones.
    """
    logger.error(f"Excepción no manejada: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Error interno del servidor",
            "type": "internal_error"
        }
    )


# Include routers
app.include_router(upload_router, prefix="/api/v1")
app.include_router(process_router, prefix="/api/v1")
app.include_router(predict_router, prefix="/api/v1")
app.include_router(report_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")



# Health check endpoint
@app.get("/health")
async def health_check():
    """
    Endpoint de verificación de salud de la aplicación.
    """
    return {
        "status": "healthy",
        "service": "pocus-backend",
        "version": "1.0.0"
    }


# Root endpoint
@app.get("/")
async def root():
    """
    Endpoint raíz con información de la API.
    """
    return {
        "message": "POCUS Backend API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "upload": "/api/v1/upload-image",
            "process": "/api/v1/process-image",
            "predict": "/api/v1/predict",
            "report": "/api/v1/generate-report"
        }
    }
class PatientCreate(BaseModel):
    nombre: str
    edad: int
    sexo: str

# Endpoints adicionales para pacientes (CRUD básico)
@app.post("/api/v1/patients", tags=["Patients"])
async def create_patient(
    patient_data: PatientCreate,
    db: Session = Depends(get_db)
):
    """
    Crea un paciente nuevo o retorna el existente si ya está registrado
    (identificado por nombre + edad).
    """
    from app.models.patient import Patient

    try:
        # Buscar si ya existe por nombre + edad
        existing = db.query(Patient).filter(
            Patient.nombre == patient_data.nombre,
            Patient.edad == patient_data.edad
        ).first()

        if existing:
            logger.info(f"Paciente ya existe: {existing.id}")
            return {
                "success": True,
                "patient_id": str(existing.id),
                "already_exists": True,
                "message": "Paciente ya registrado"
            }

        # Crear nuevo paciente
        patient = Patient(
            nombre=patient_data.nombre,
            edad=patient_data.edad,
            sexo=patient_data.sexo
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)

        logger.info(f"Paciente creado: {patient.id}")
        return {
            "success": True,
            "patient_id": str(patient.id),
            "already_exists": False,
            "message": "Paciente registrado exitosamente"
        }

    except Exception as e:
        logger.error(f"Error al crear paciente: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/patients/{patient_id}", tags=["Patients"])
async def get_patient(patient_id: str, db = Depends(get_db)):
    """
    Obtiene un paciente por ID.
    """
    from app.models.patient import Patient
    import uuid
    
    try:
        patient = db.query(Patient).filter(Patient.id == uuid.UUID(patient_id)).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Paciente no encontrado")
        
        return patient.to_dict()
    except ValueError:
        raise HTTPException(status_code=400, detail="ID de paciente inválido")
    except Exception as e:
        logger.error(f"Error al obtener paciente: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/patients/{patient_id}/measurements", tags=["Patients"])
async def get_patient_measurements(patient_id: str, db = Depends(get_db)):
    """
    Obtiene todas las mediciones de un paciente.
    """
    from app.models.measurement import Measurement
    import uuid
    
    try:
        measurements = db.query(Measurement).filter(
            Measurement.patient_id == uuid.UUID(patient_id)
        ).order_by(Measurement.created_at.desc()).all()
        
        return [m.to_dict() for m in measurements]
    except ValueError:
        raise HTTPException(status_code=400, detail="ID de paciente inválido")
    except Exception as e:
        logger.error(f"Error al obtener mediciones: {e}")
        raise HTTPException(status_code=500, detail=str(e))



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.app_env == "development"
    )
