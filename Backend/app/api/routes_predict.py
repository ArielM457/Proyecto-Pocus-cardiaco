"""
Rutas API para predicción clínica.
POST /predict  → busca mediciones del paciente en BD y llama a GPT-4o
"""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.measurement_schema import (
    PredictFromPatientRequest,
    PredictDetailedResponse,
    PredictionDetail
)
from app.services.model_inference_service import model_inference_service
from app.models.patient import Patient
from app.models.measurement import Measurement

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/predict",
    tags=["Predict"],
    responses={
        400: {"description": "Datos insuficientes para predicción"},
        404: {"description": "Paciente no encontrado"},
        500: {"description": "Error interno del servidor"}
    }
)


@router.post("", response_model=PredictDetailedResponse)
async def predict_dvi(
    request: PredictFromPatientRequest,
    db: Session = Depends(get_db)
) -> PredictDetailedResponse:
    """
    Genera predicción clínica para un paciente buscando sus mediciones en BD.

    Busca la medición más reciente del paciente (EPSS y/o TAPSE) y envía
    los datos a GPT-4o para análisis clínico estructurado.

    Funciona con solo EPSS, solo TAPSE, o ambos.
    """
    logger.info(f"Predicción solicitada para paciente: {request.patient_id}")

    # Verificar que el paciente existe
    patient = db.query(Patient).filter(
        Patient.id == request.patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail=f"Paciente con ID {request.patient_id} no encontrado"
        )

    # Buscar mediciones del paciente — EPSS y TAPSE pueden estar en registros separados
    measurements = db.query(Measurement).filter(
        Measurement.patient_id == request.patient_id
    ).order_by(Measurement.created_at.desc()).all()

    if not measurements:
        raise HTTPException(
            status_code=404,
            detail="El paciente no tiene mediciones registradas"
        )

    # Tomar el valor más reciente de cada métrica
    epss_mm  = next((m.epss_mm  for m in measurements if m.epss_mm  is not None), None)
    tapse_mm = next((m.tapse_mm for m in measurements if m.tapse_mm is not None), None)

    # Referencia al measurement más reciente para actualizar dvi_probability
    latest_measurement = measurements[0]

    if epss_mm is None and tapse_mm is None:
        raise HTTPException(
            status_code=400,
            detail="No se encontraron mediciones de EPSS ni TAPSE para este paciente"
        )

    try:
        # Llamar al servicio de predicción (GPT-4o)
        result = model_inference_service.predict_from_measurements(
            epss_mm=epss_mm,
            tapse_mm=tapse_mm,
            edad=patient.edad,
            sexo=patient.sexo
        )

        # Guardar probabilidad VI en el measurement más reciente
        prob_vi = result.get("probabilidad_disfuncion_vi")
        if prob_vi is not None:
            latest_measurement.dvi_probability = prob_vi
            db.commit()
            logger.info(f"dvi_probability actualizado: {prob_vi}")

        return PredictDetailedResponse(
            success=True,
            patient_id=request.patient_id,
            epss_mm=epss_mm,
            tapse_mm=tapse_mm,
            prediccion=PredictionDetail(
                probabilidad_disfuncion_vi=result.get("probabilidad_disfuncion_vi"),
                probabilidad_disfuncion_vd=result.get("probabilidad_disfuncion_vd"),
                clasificacion_vi=result.get("clasificacion_vi", "NO_EVALUADO"),
                clasificacion_vd=result.get("clasificacion_vd", "NO_EVALUADO"),
                fevi_estimada=result.get("fevi_estimada"),
                resumen_clinico=result.get("resumen_clinico", "")
            ),
            measurement_id=latest_measurement.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado en predict_dvi: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error en predicción: {str(e)}"
        )