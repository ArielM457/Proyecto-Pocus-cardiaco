"""
Rutas API para procesamiento de imágenes POCUS.
POST /process-image
"""

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.measurement_schema import ProcessImageRequest, ProcessImageResponse
from app.services.measurement_service import measurement_service
from app.models.patient import Patient

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/process-image",
    tags=["Process"],
    responses={
        400: {"description": "Solicitud inválida"},
        404: {"description": "Paciente no encontrado"},
        422: {"description": "No se pudo procesar la imagen"},
        500: {"description": "Error interno del servidor"}
    }
)


@router.post("", response_model=ProcessImageResponse)
async def process_image(
    request: ProcessImageRequest,
    db: Session = Depends(get_db)
) -> ProcessImageResponse:
    """
    Procesa una imagen POCUS y extrae la medición cardíaca solicitada.

    Según `tipo_medicion`:
    - **epss**: Mide la separación entre valva anterior mitral y septum (modo M paraesternal)
    - **tapse**: Mide la excursión sistólica del anillo tricuspídeo (modo M apical)

    La respuesta incluye el valor en mm y la clasificación clínica correspondiente.
    """
    logger.info(
        f"Procesando imagen [{request.tipo_medicion.upper()}]: {request.image_url}"
    )

    # Verificar paciente si se proporcionó
    if request.patient_id:
        patient = db.query(Patient).filter(
            Patient.id == request.patient_id
        ).first()
        if not patient:
            raise HTTPException(
                status_code=404,
                detail=f"Paciente con ID {request.patient_id} no encontrado"
            )

    try:
        result = measurement_service.process_and_measure(
            image_url=request.image_url,
            tipo_medicion=request.tipo_medicion,
            scale_mm=request.scale_mm,
            scale_pixels_per_cm=request.scale_pixels_per_cm,
            patient_id=request.patient_id,
            db=db
        )

        return ProcessImageResponse(
            success=True,
            tipo_medicion=result["tipo_medicion"],
            image_url=result["image_url"],
            epss_mm=result.get("epss_mm"),
            tapse_mm=result.get("tapse_mm"),
            metodo_deteccion=result.get("metodo_deteccion"),
            distancia_pixels=result.get("distancia_pixels"),
            px_per_mm=result.get("px_per_mm"),
            clasificacion_clinica=result.get("clasificacion_clinica"),
            measurement_id=result.get("measurement_id")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado en process_image: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error al procesar imagen: {str(e)}"
        )