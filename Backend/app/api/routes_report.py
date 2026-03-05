"""
Rutas API para generación de reportes clínicos.
POST /generate-report
POST /generate-report/simple
"""

import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.measurement_schema import GenerateReportRequest, GenerateReportResponse
from app.services.clinical_ai_service import clinical_ai_service
from app.models.patient import Patient
from app.models.measurement import Measurement

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/generate-report",
    tags=["Report"],
    responses={
        400: {"description": "Solicitud inválida"},
        404: {"description": "Paciente o medición no encontrado"},
        500: {"description": "Error interno del servidor"}
    }
)


class SimpleReportRequest(BaseModel):
    """Request para reporte sin base de datos."""
    patient_id: UUID
    epss_mm: Optional[float] = Field(None, gt=0)
    tapse_mm: Optional[float] = Field(None, gt=0)
    vd_vi_ratio: Optional[float] = None
    vi_diameter_mm: Optional[float] = None
    edad: int = Field(0, ge=0)
    sexo: str = "Otro"
    template: str = "TEMPLATE_A"


@router.post("", response_model=GenerateReportResponse)
async def generate_report(
    request: GenerateReportRequest,
    db: Session = Depends(get_db)
) -> GenerateReportResponse:
    """
    Genera reporte clínico completo buscando datos del paciente en BD.

    Busca las mediciones más recientes (EPSS y/o TAPSE pueden estar
    en registros separados) y la última predicción disponible.
    """
    logger.info(f"Generando reporte para paciente: {request.patient_id}")

    # Verificar paciente
    patient = db.query(Patient).filter(
        Patient.id == request.patient_id
    ).first()
    if not patient:
        raise HTTPException(
            status_code=404,
            detail=f"Paciente con ID {request.patient_id} no encontrado"
        )

    # Buscar todas las mediciones del paciente ordenadas por fecha
    measurements = db.query(Measurement).filter(
        Measurement.patient_id == request.patient_id
    ).order_by(Measurement.created_at.desc()).all()

    if not measurements:
        raise HTTPException(
            status_code=404,
            detail="El paciente no tiene mediciones registradas"
        )

    # Tomar el valor más reciente de cada métrica
    epss_mm        = next((m.epss_mm        for m in measurements if m.epss_mm        is not None), None)
    tapse_mm       = next((m.tapse_mm       for m in measurements if m.tapse_mm       is not None), None)
    dvi_probability = next((m.dvi_probability for m in measurements if m.dvi_probability is not None), None)

    if epss_mm is None and tapse_mm is None:
        raise HTTPException(
            status_code=400,
            detail="No hay mediciones de EPSS ni TAPSE para generar el reporte"
        )

    # Construir datos clínicos enriquecidos para el reporte
    patient_data = {
        "patient_id": str(patient.id),
        "edad": patient.edad,
        "sexo": patient.sexo,
        "mediciones": {
            "EPSS_mm": epss_mm,
            "TAPSE_mm": tapse_mm,
        },
        "prediccion": {
            "probabilidad_disfuncion_vi": dvi_probability,
            "umbral_clasificacion": 0.5
        }
    }

    try:
        report_content = clinical_ai_service.generate_report_simple(
            patient_data=patient_data,
            template=request.template
        )

        logger.info(f"Reporte generado para paciente {request.patient_id}")

        return GenerateReportResponse(
            success=True,
            report=report_content,
            generated_at=datetime.now(timezone.utc)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al generar reporte: {e}")
        raise HTTPException(status_code=500, detail=f"Error al generar reporte: {str(e)}")


@router.post("/simple", response_model=GenerateReportResponse)
async def generate_report_simple(
    request: SimpleReportRequest
) -> GenerateReportResponse:
    """
    Genera reporte clínico sin usar la base de datos.
    Útil para testing o casos donde se tienen los valores directamente.
    """
    logger.info(f"Generando reporte simple para paciente: {request.patient_id}")

    if request.epss_mm is None and request.tapse_mm is None:
        raise HTTPException(
            status_code=400,
            detail="Se requiere al menos EPSS o TAPSE para generar el reporte"
        )

    patient_data = {
        "patient_id": str(request.patient_id),
        "edad": request.edad,
        "sexo": request.sexo,
        "mediciones": {
            "EPSS_mm": request.epss_mm,
            "TAPSE_mm": request.tapse_mm,
            "Relacion_VD_VI": request.vd_vi_ratio,
            "Diametro_VI_mm": request.vi_diameter_mm
        },
        "prediccion": {
            "probabilidad_disfuncion_vi": None,
            "umbral_clasificacion": 0.5
        }
    }

    try:
        report_content = clinical_ai_service.generate_report_simple(
            patient_data=patient_data,
            template=request.template
        )

        return GenerateReportResponse(
            success=True,
            report=report_content,
            generated_at=datetime.now(timezone.utc)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al generar reporte simple: {e}")
        raise HTTPException(status_code=500, detail=f"Error al generar reporte: {str(e)}")