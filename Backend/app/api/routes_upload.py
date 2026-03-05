"""
Rutas API para upload de imágenes.
POST /upload-image
"""

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, Query
from pydantic import Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.blob_service import blob_service

# Logger
logger = logging.getLogger(__name__)

# Router
router = APIRouter(
    prefix="/upload-image",
    tags=["Upload"],
    responses={
        400: {"description": "Solicitud inválida"},
        500: {"description": "Error interno del servidor"}
    }
)


@router.post("")
async def upload_image(
    file: UploadFile = File(..., description="Archivo de imagen JPEG"),
    patient_id: Optional[str] = Form(None, description="ID opcional del paciente")
) -> dict:
    """
    Sube una imagen POCUS a Azure Blob Storage.
    
    Args:
        file: Archivo de imagen (JPEG)
        patient_id: ID opcional del paciente para organizar
        
    Returns:
        dict: URL pública de la imagen y nombre del archivo
        
    Raises:
        HTTPException: Si el tipo de archivo es inválido o hay error al subir
    """
    logger.info(f"Iniciando upload de imagen: {file.filename}")
    
    # Validar tipo de archivo
    allowed_types = ["image/jpeg", "image/jpg", "image/png"]
    if file.content_type not in allowed_types:
        logger.warning(f"Tipo de archivo no válido: {file.content_type}")
        raise HTTPException(
            status_code=400,
            detail=f"Tipo de archivo no válido. Tipos permitidos: {', '.join(allowed_types)}"
        )
    
    try:
        # Subir imagen
        image_url, filename = await blob_service.upload_image(
            file=file,
            patient_id=patient_id
        )
        
        logger.info(f"Imagen subida exitosamente: {image_url}")
        
        return {
            "success": True,
            "image_url": image_url,
            "filename": filename,
            "content_type": file.content_type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al subir imagen: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error al subir imagen: {str(e)}"
        )


@router.delete("")
async def delete_image(
    image_url: str = Query(..., description="URL de la imagen a eliminar")
) -> dict:
    """
    Elimina una imagen del Blob Storage.
    
    Args:
        image_url: URL de la imagen a eliminar
        
    Returns:
        dict: Confirmación de eliminación
    """
    logger.info(f"Eliminando imagen: {image_url}")
    
    try:
        blob_service.delete_image(image_url)
        
        return {
            "success": True,
            "message": "Imagen eliminada exitosamente"
        }
        
    except Exception as e:
        logger.error(f"Error al eliminar imagen: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error al eliminar imagen: {str(e)}"
        )



