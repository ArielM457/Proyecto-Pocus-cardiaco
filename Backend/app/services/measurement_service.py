"""
Servicio de mediciones cardíacas.
Orquesta los servicios especializados de EPSS y TAPSE,
persiste los resultados en base de datos y devuelve
la clasificación clínica correspondiente.
"""

import logging
from typing import Dict, Optional, Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.measurement import Measurement
from app.services.blob_service import blob_service
from app.services.epss_processing_service import epss_service
from app.services.tapse_processing_service import tapse_service

logger = logging.getLogger(__name__)

# Tipos de medición soportados
VALID_MEASUREMENT_TYPES = {"epss", "tapse"}


class MeasurementService:
    """
    Orquestador de mediciones cardíacas POCUS.

    Responsabilidades:
      - Recibir la solicitud con tipo de medición
      - Delegar al servicio especializado (EPSS o TAPSE)
      - Persistir resultado en base de datos
      - Retornar resultado estructurado con clasificación clínica
    """

    def __init__(self) -> None:
        self.epss_service  = epss_service
        self.tapse_service = tapse_service
        logger.info("MeasurementService inicializado")

    # ────────────────────────────────────────────────────────────────────
    # API pública principal
    # ────────────────────────────────────────────────────────────────────

    def process_and_measure(
        self,
        image_url: str,
        tipo_medicion: str,
        scale_mm: float = 10.0,
        scale_pixels_per_cm: Optional[float] = None,
        patient_id: Optional[UUID] = None,
        db: Optional[Session] = None
    ) -> Dict[str, Any]:
        """
        Pipeline completo: descarga imagen → delega al servicio correcto
        → persiste en BD → retorna resultado clínico.

        Args:
            image_url:            URL de la imagen en Azure Blob
            tipo_medicion:        "epss" o "tapse"
            scale_mm:             Milímetros por cm en la escala visual (default 10)
            scale_pixels_per_cm:  Píxeles por cm si se conoce (opcional)
            patient_id:           UUID del paciente para persistencia (opcional)
            db:                   Sesión SQLAlchemy (opcional)

        Returns:
            Dict con la medición en mm, clasificación clínica y metadatos.
        """
        tipo = tipo_medicion.lower().strip()

        if tipo not in VALID_MEASUREMENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"tipo_medicion '{tipo_medicion}' no válido. "
                    f"Valores aceptados: {sorted(VALID_MEASUREMENT_TYPES)}"
                )
            )

        try:
            # 1. Descargar imagen desde Blob
            image = self._load_image(image_url)

            # 2. Delegar al servicio especializado
            if tipo == "epss":
                result = self.epss_service.process(
                    image=image,
                    scale_mm_per_cm=scale_mm,
                    scale_pixels_per_cm=scale_pixels_per_cm
                )
                metric_key   = "epss_mm"
                metric_value = result["epss_mm"]

            else:  # tapse
                result = self.tapse_service.process(
                    image=image,
                    scale_mm_per_cm=scale_mm,
                    scale_pixels_per_cm=scale_pixels_per_cm
                )
                metric_key   = "tapse_mm"
                metric_value = result["tapse_mm"]

            # 3. Construir respuesta base
            response: Dict[str, Any] = {
                "success":              True,
                "tipo_medicion":        tipo,
                "image_url":            image_url,
                metric_key:             metric_value,
                "metodo_deteccion":     result.get("metodo_deteccion"),
                "distancia_pixels":     result.get("distancia_pixels"),
                "px_per_mm":            result.get("px_per_mm"),
                "clasificacion_clinica": result.get("clasificacion_clinica"),
            }

            # 4. Persistir en base de datos si se proporcionan patient_id y db
            if patient_id and db:
                measurement_id = self._save_to_db(
                    db=db,
                    patient_id=patient_id,
                    image_url=image_url,
                    tipo=tipo,
                    metric_value=metric_value,
                    scale_factor=result.get("px_per_mm", 1.0)
                )
                response["measurement_id"] = str(measurement_id)
                logger.info(f"Medición guardada. ID: {measurement_id}")

            logger.info(
                f"[{tipo.upper()}] {metric_value:.2f} mm "
                f"→ {result['clasificacion_clinica']['clasificacion']}"
            )
            return response

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error en MeasurementService.process_and_measure: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al procesar medición: {str(e)}"
            )

    # ────────────────────────────────────────────────────────────────────
    # Helpers privados
    # ────────────────────────────────────────────────────────────────────

    def _load_image(self, image_url: str):
        """
        Descarga la imagen desde Azure Blob y la decodifica a numpy BGR.
        """
        import cv2
        import numpy as np

        try:
            image_bytes = blob_service.download_image(image_url)
            nparr = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if image is None:
                raise ValueError("No se pudo decodificar la imagen.")

            logger.info(f"Imagen cargada. Shape: {image.shape}")
            return image

        except Exception as e:
            logger.error(f"Error al cargar imagen desde Blob: {e}")
            raise HTTPException(
                status_code=400,
                detail=f"No se pudo cargar la imagen: {str(e)}"
            )

    def _save_to_db(
        self,
        db: Session,
        patient_id: UUID,
        image_url: str,
        tipo: str,
        metric_value: float,
        scale_factor: float
    ) -> UUID:
        """
        Persiste la medición en la tabla measurements.
        Solo llena el campo correspondiente al tipo de medición.
        """
        measurement = Measurement(
            patient_id=patient_id,
            image_url=image_url,
            epss_mm=metric_value  if tipo == "epss"  else None,
            tapse_mm=metric_value if tipo == "tapse" else None,
            vd_vi_ratio=None,
            vi_diameter_mm=None,
            scale_factor=scale_factor
        )
        db.add(measurement)
        db.commit()
        db.refresh(measurement)
        return measurement.id


# Instancia singleton
measurement_service = MeasurementService()