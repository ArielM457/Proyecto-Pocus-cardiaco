"""
Servicio de procesamiento de imágenes con Visión Computacional.
Pipeline para extracción de métricas cardíacas de imágenes POCUS.
"""

import logging
from typing import Tuple, Optional, Dict, Any
from io import BytesIO

import cv2
import numpy as np
from fastapi import HTTPException

from app.services.blob_service import blob_service

# Logger
logger = logging.getLogger(__name__)


class ImageProcessingService:
    """
    Servicio de procesamiento de imágenes médicas POCUS.
    Implementa pipeline de visión computacional para extraer métricas cardíacas.
    """
    
    # Constantes del procesamiento
    DEFAULT_GAUSSIAN_KERNEL_SIZE = (5, 5)
    CANNY_THRESHOLD1 = 50
    CANNY_THRESHOLD2 = 150
    CONTOUR_MIN_AREA = 500
    
    def __init__(self) -> None:
        """Inicializa el servicio de procesamiento de imágenes."""
        pass
    
    def load_image_from_url(self, image_url: str) -> np.ndarray:
        """
        Carga una imagen desde una URL.
        
        Args:
            image_url: URL de la imagen en Azure Blob
            
        Returns:
            np.ndarray: Imagen en formato numpy
            
        Raises:
            HTTPException: Si no se puede cargar la imagen
        """
        try:
            # Descargar imagen desde Blob
            image_bytes = blob_service.download_image(image_url)
            
            # Convertir bytes a numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            
            # Decodificar imagen
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                raise ValueError("No se pudo decodificar la imagen")
            
            logger.info(f"Imagen cargada exitosamente. Shape: {image.shape}")
            return image
            
        except Exception as e:
            logger.error(f"Error al cargar imagen: {e}")
            raise HTTPException(
                status_code=400,
                detail=f"Error al cargar imagen: {str(e)}"
            )
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocesa la imagen: conversión a grayscale y filtro Gaussiano.
        
        Args:
            image: Imagen original en color
            
        Returns:
            np.ndarray: Imagen preprocesada en grayscale
        """
        # Convertir a escala de grises
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Aplicar filtro Gaussiano para reducir ruido
        blurred = cv2.GaussianBlur(
            gray,
            self.DEFAULT_GAUSSIAN_KERNEL_SIZE,
            0
        )
        
        logger.debug("Imagen preprocesada: grayscale + gaussian blur")
        return blurred
    
    def detect_edges(self, image: np.ndarray) -> np.ndarray:
        """
        Detecta bordes en la imagen usando Canny.
        
        Args:
            image: Imagen preprocesada en grayscale
            
        Returns:
            np.ndarray: Imagen con bordes detectados
        """
        edges = cv2.Canny(
            image,
            self.CANNY_THRESHOLD1,
            self.CANNY_THRESHOLD2
        )
        
        logger.debug(f"Bordes detectados. Canny thresholds: {self.CANNY_THRESHOLD1}, {self.CANNY_THRESHOLD2}")
        return edges
    
    def find_contours(self, edges: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Encuentra contornos en la imagen de bordes.
        
        Args:
            edges: Imagen con bordes detectados
            
        Returns:
            Tuple[np.ndarray, np.ndarray]: (contornos, jerarquía)
        """
        contours, hierarchy = cv2.findContours(
            edges,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )
        
        # Filtrar contornos por área mínima
        valid_contours = [
            cnt for cnt in contours 
            if cv2.contourArea(cnt) >= self.CONTOUR_MIN_AREA
        ]
        
        logger.debug(f"Contornos encontrados: {len(contours)}, válidos: {len(valid_contours)}")
        return np.array(valid_contours), hierarchy
    
    def find_cardiac_structures(
        self,
        image: np.ndarray,
        contours: np.ndarray
    ) -> Dict[str, Optional[np.ndarray]]:
        """
        Identifica estructuras cardíacas basándose en contornos.
        
        Args:
            image: Imagen original
            contornos: Lista de contornos válidos
            
        Returns:
            Dict[str, Optional[np.ndarray]]: Diccionario con estructuras identificadas
        """
        structures = {
            "left_ventricle": None,
            "right_ventricle": None,
            "mitral_valve": None,
            "aortic_valve": None
        }
        
        if len(contours) == 0:
            return structures
        
        # Ordenar contornos por área (de mayor a menor)
        sorted_contours = sorted(contours, key=cv2.contourArea, reverse=True)
        
        # Asumir que el contorno más grande es el ventrículo izquierdo
        if len(sorted_contours) > 0:
            structures["left_ventricle"] = sorted_contours[0]
        
        # El segundo contorno más grande podría ser el ventrículo derecho
        if len(sorted_contours) > 1:
            structures["right_ventricle"] = sorted_contours[1]
        
        # Buscar estructuras que parezcan válvulas (contornos elongados)
        for i, contour in enumerate(sorted_contours[2:], start=2):
            perimeter = cv2.arcLength(contour, True)
            if perimeter > 0:
                circularity = 4 * np.pi * cv2.contourArea(contour) / (perimeter ** 2)
                
                # Válvulas tienen forma más circular
                if circularity > 0.5 and structures["mitral_valve"] is None:
                    structures["mitral_valve"] = contour
                elif circularity > 0.5 and structures["aortic_valve"] is None:
                    structures["aortic_valve"] = contour
        
        logger.debug(f"Estructuras identificadas: {[k for k, v in structures.items() if v is not None]}")
        return structures
    
    def calculate_pixel_distance(
        self,
        point1: Tuple[int, int],
        point2: Tuple[int, int]
    ) -> float:
        """
        Calcula la distancia euclidiana entre dos puntos.
        
        Args:
            point1: Primera coordenada (x, y)
            point2: Segunda coordenada (x, y)
            
        Returns:
            float: Distancia en píxeles
        """
        return np.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    def convert_pixels_to_mm(
        self,
        pixel_distance: float,
        scale_pixels: float,
        scale_mm: float
    ) -> float:
        """
        Convierte distancia en píxeles a milímetros usando escala conocida.
        
        Args:
            pixel_distance: Distancia en píxeles
            scale_pixels: Cantidad de píxeles que representan la escala
            scale_mm: Cantidad de mm que representan la escala
            
        Returns:
            float: Distancia en milímetros
        """
        if scale_pixels <= 0:
            raise ValueError("scale_pixels debe ser mayor que 0")
        
        mm_per_pixel = scale_mm / scale_pixels
        return pixel_distance * mm_per_pixel
    
    def detect_scale_bar(self, image: np.ndarray) -> Optional[float]:
        """
        Detecta la barra de escala en la imagen.
        Esta es una implementación básica - en producción se usaría OCR o ML.
        
        Args:
            image: Imagen original
            
        Returns:
            Optional[float]: Factor de escala (píxeles por mm) si se detecta
        """
        # Implementación simplificada
        # En una versión completa, esto usaría detección de texto o patrones
        # Por ahora, retornamos None para indicar que no se detectó
        logger.warning("Detección de barra de escala no implementada")
        return None
    
    def process_image(
        self,
        image_url: str,
        scale_mm: float = 10.0,
        known_scale_pixels: float = 100.0
    ) -> Dict[str, Any]:
        """
        Ejecuta el pipeline completo de procesamiento de imagen.
        
        Args:
            image_url: URL de la imagen
            scale_mm: Escala visible en mm (default 10mm)
            known_scale_pixels: Píxeles que corresponden a scale_mm
            
        Returns:
            Dict[str, Any]: Diccionario con resultados del procesamiento
        """
        try:
            # Cargar imagen
            image = self.load_image_from_url(image_url)
            
            # Preprocesar
            preprocessed = self.preprocess_image(image)
            
            # Detectar bordes
            edges = self.detect_edges(preprocessed)
            
            # Encontrar contornos
            contours, hierarchy = self.find_contours(edges)
            
            # Identificar estructuras
            structures = self.find_cardiac_structures(image, contours)
            
            # Calcular factor de escala
            scale_factor = known_scale_pixels / scale_mm  # pixels per mm
            
            logger.info(f"Procesamiento completado. Factor de escala: {scale_factor:.4f} px/mm")
            
            return {
                "success": True,
                "image_shape": image.shape,
                "num_contours": len(contours),
                "structures_found": {k: v is not None for k, v in structures.items()},
                "scale_factor": scale_factor,
                "scale_mm": scale_mm,
                "scale_pixels": known_scale_pixels
            }
            
        except Exception as e:
            logger.error(f"Error en procesamiento de imagen: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al procesar imagen: {str(e)}"
            )


# Instancia singleton del servicio
image_processing_service = ImageProcessingService()
