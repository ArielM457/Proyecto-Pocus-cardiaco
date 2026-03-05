"""
Servicio de procesamiento de imágenes POCUS para medición de EPSS.

EPSS (E-Point Septal Separation):
  Distancia entre la valva anterior de la válvula mitral (punto E)
  y el septum interventricular, medida en modo M.

Clasificación clínica:
  < 7mm   → Función sistólica NORMAL (FEVI ≥ 50%)
  7-10mm  → Disfunción LEVE (FEVI < 50%)
  > 10mm  → Disfunción MODERADA-SEVERA (FEVI < 40%)
"""

import logging
from typing import Optional, Dict, Any, Tuple

import cv2
import numpy as np
from fastapi import HTTPException

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Clasificación clínica
# ──────────────────────────────────────────────

def classify_epss(epss_mm: float) -> Dict[str, Any]:
    if epss_mm < 7.0:
        return {
            "clasificacion": "NORMAL",
            "descripcion": "Función sistólica del ventrículo izquierdo conservada",
            "fevi_estimada": "≥ 50%",
            "severidad": 0
        }
    elif epss_mm <= 10.0:
        return {
            "clasificacion": "DISFUNCION_LEVE",
            "descripcion": "Posible disfunción sistólica leve del ventrículo izquierdo",
            "fevi_estimada": "Borderline, posiblemente ≥ 50%",
            "severidad": 1
        }
    else:
        return {
            "clasificacion": "DISFUNCION_MODERADA_SEVERA",
            "descripcion": "Disfunción sistólica del ventrículo izquierdo sugerida",
            "fevi_estimada": "< 50%",
            "severidad": 2
        }

# ──────────────────────────────────────────────
# Servicio principal
# ──────────────────────────────────────────────

class EPSSProcessingService:
    """
    Servicio dedicado exclusivamente a la medición de EPSS en imágenes
    de modo M ecocardiográfico.

    Estrategia dual:
      1. Si la imagen tiene marcadores de color (línea azul + verde):
         detecta las líneas por rango HSV y mide la distancia directamente.
      2. Si no hay marcadores:
         analiza el perfil de intensidad vertical del modo M para detectar
         automáticamente el septum y la excursión máxima de la valva mitral.
    """

    # ── Umbrales HSV para detección de líneas de color ──────────────────
    # Línea azul (valva anterior mitral - punto E)
    BLUE_HSV_LOWER = np.array([100, 120, 80])
    BLUE_HSV_UPPER = np.array([130, 255, 255])

    # Línea verde (septum interventricular)
    GREEN_HSV_LOWER = np.array([40, 80, 80])
    GREEN_HSV_UPPER = np.array([80, 255, 255])

    # Píxeles mínimos para considerar que una línea existe
    MIN_LINE_PIXELS = 20

    # ── Parámetros de análisis automático ───────────────────────────────
    # Fracción de la imagen que se analiza (zona central del modo M)
    ANALYSIS_ZONE_FRACTION = 0.5

    def __init__(self) -> None:
        logger.info("EPSSProcessingService inicializado")

    # ────────────────────────────────────────────────────────────────────
    # API pública
    # ────────────────────────────────────────────────────────────────────

    def process(
        self,
        image: np.ndarray,
        scale_mm_per_cm: float = 10.0,
        scale_pixels_per_cm: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Pipeline completo de medición EPSS.

        Args:
            image:               Imagen en formato numpy BGR (modo M)
            scale_mm_per_cm:     Milímetros reales por cada cm en la escala visual
            scale_pixels_per_cm: Píxeles que equivalen a 1 cm en la escala.
                                 Si es None, se intenta detectar automáticamente.

        Returns:
            Dict con epss_mm, clasificación clínica y metadatos de detección.
        """
        try:
            # 1. Resolver factor de escala
            px_per_mm = self._resolve_scale(image, scale_mm_per_cm, scale_pixels_per_cm)

            # 2. Intentar detección con líneas de color
            result = self._detect_with_color_markers(image, px_per_mm)

            # 3. Si no hay líneas, usar análisis automático
            if result is None:
                logger.info("No se detectaron marcadores de color. Usando análisis automático.")
                result = self._detect_automatic(image, px_per_mm)

            if result is None:
                raise ValueError("No se pudo determinar el EPSS en esta imagen.")

            # 4. Clasificar clínicamente
            result["clasificacion_clinica"] = classify_epss(result["epss_mm"])

            logger.info(
                f"EPSS calculado: {result['epss_mm']:.2f} mm "
                f"→ {result['clasificacion_clinica']['clasificacion']}"
            )
            return result

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error en EPSSProcessingService.process: {e}")
            raise HTTPException(
                status_code=422,
                detail=f"Error al calcular EPSS: {str(e)}"
            )

    # ────────────────────────────────────────────────────────────────────
    # Detección con marcadores de color
    # ────────────────────────────────────────────────────────────────────

    def _detect_with_color_markers(
        self,
        image: np.ndarray,
        px_per_mm: float
    ) -> Optional[Dict[str, Any]]:
        """
        Detecta la línea azul (valva mitral) y verde (septum) por color HSV
        y calcula la distancia entre ellas.
        """
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        blue_mask  = cv2.inRange(hsv, self.BLUE_HSV_LOWER,  self.BLUE_HSV_UPPER)
        green_mask = cv2.inRange(hsv, self.GREEN_HSV_LOWER, self.GREEN_HSV_UPPER)

        blue_pixels  = np.count_nonzero(blue_mask)
        green_pixels = np.count_nonzero(green_mask)

        logger.debug(f"Píxeles azul: {blue_pixels}, verde: {green_pixels}")

        if blue_pixels < self.MIN_LINE_PIXELS or green_pixels < self.MIN_LINE_PIXELS:
            return None

        # Posición Y media de cada línea (coordenada vertical)
        blue_y  = self._mean_y_of_mask(blue_mask)
        green_y = self._mean_y_of_mask(green_mask)

        if blue_y is None or green_y is None:
            return None

        distance_px = abs(blue_y - green_y)
        epss_mm = distance_px / px_per_mm

        return {
            "epss_mm": round(epss_mm, 2),
            "metodo_deteccion": "marcadores_color",
            "distancia_pixels": round(distance_px, 1),
            "linea_valva_mitral_y": blue_y,
            "linea_septum_y": green_y,
            "px_per_mm": round(px_per_mm, 4)
        }

    @staticmethod
    def _mean_y_of_mask(mask: np.ndarray) -> Optional[float]:
        """Retorna la coordenada Y media de los píxeles activos en una máscara."""
        coords = np.argwhere(mask > 0)
        if len(coords) == 0:
            return None
        return float(np.mean(coords[:, 0]))  # coords[:, 0] = filas = Y

    # ────────────────────────────────────────────────────────────────────
    # Detección automática (sin marcadores)
    # ────────────────────────────────────────────────────────────────────

    def _detect_automatic(
        self,
        image: np.ndarray,
        px_per_mm: float
    ) -> Optional[Dict[str, Any]]:
        """
        Analiza el perfil de intensidad del modo M para detectar:
          - Septum: banda brillante superior más estable (poca varianza temporal)
          - Valva mitral: excursión con mayor amplitud de movimiento (alta varianza)

        Estrategia:
          Se analiza la zona central horizontal de la imagen (donde el cursor
          del modo M captura los datos más limpios). Se proyecta el perfil
          vertical de intensidad y se buscan los picos característicos.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        # Tomar la franja central horizontal
        x_start = int(w * (0.5 - self.ANALYSIS_ZONE_FRACTION / 2))
        x_end   = int(w * (0.5 + self.ANALYSIS_ZONE_FRACTION / 2))
        strip   = gray[:, x_start:x_end]

        # Perfil de intensidad media por fila
        intensity_profile = np.mean(strip, axis=1).astype(np.float32)

        # Suavizar para reducir ruido
        smoothed = cv2.GaussianBlur(
            intensity_profile.reshape(-1, 1),
            (15, 1), 0
        ).flatten()

        # Varianza por fila (indica movimiento → valva mitral tiene alta varianza)
        variance_profile = np.var(strip.astype(np.float32), axis=1)
        variance_smoothed = cv2.GaussianBlur(
            variance_profile.reshape(-1, 1),
            (15, 1), 0
        ).flatten()

        # Zona de análisis: descartar el 15% superior e inferior (bordes con texto)
        margin = int(h * 0.15)
        analysis_start = margin
        analysis_end   = h - margin

        # ── Septum: alta intensidad + baja varianza (estructura estática brillante)
        septum_score = (
            smoothed[analysis_start:analysis_end] /
            (variance_smoothed[analysis_start:analysis_end] + 1e-5)
        )
        septum_local_idx = int(np.argmax(septum_score))
        septum_y = analysis_start + septum_local_idx

        # ── Valva mitral: alta varianza (estructura móvil) en zona inferior al septum
        search_start = septum_y + int(h * 0.05)  # al menos 5% por debajo del septum
        if search_start >= analysis_end:
            return None

        mitral_zone_variance = variance_smoothed[search_start:analysis_end]
        mitral_local_idx = int(np.argmax(mitral_zone_variance))
        mitral_y = search_start + mitral_local_idx

        distance_px = abs(mitral_y - septum_y)
        if distance_px < 3:
            logger.warning("Distancia automática muy pequeña, posible error de detección")
            return None

        epss_mm = distance_px / px_per_mm

        return {
            "epss_mm": round(epss_mm, 2),
            "metodo_deteccion": "analisis_automatico",
            "distancia_pixels": round(distance_px, 1),
            "linea_valva_mitral_y": mitral_y,
            "linea_septum_y": septum_y,
            "px_per_mm": round(px_per_mm, 4)
        }

    # ────────────────────────────────────────────────────────────────────
    # Escala
    # ────────────────────────────────────────────────────────────────────

    def _resolve_scale(
        self,
        image: np.ndarray,
        scale_mm_per_cm: float,
        scale_pixels_per_cm: Optional[float]
    ) -> float:
        """
        Determina el factor px/mm.
        Si no se provee scale_pixels_per_cm, intenta detectar
        la escala lateral (marcas de cm) de la imagen.
        """
        if scale_pixels_per_cm is not None:
            return scale_pixels_per_cm / scale_mm_per_cm

        detected = self._detect_scale_from_rulers(image)
        if detected is not None:
            logger.info(f"Escala detectada automáticamente: {detected:.3f} px/mm")
            return detected

        # Fallback: estimación basada en altura total de la imagen
        # Las imágenes POCUS de modo M suelen cubrir ~20 cm de profundidad
        h = image.shape[0]
        fallback_px_per_mm = h / (20.0 * scale_mm_per_cm)
        logger.warning(
            f"Escala no detectada. Usando estimación por defecto: "
            f"{fallback_px_per_mm:.3f} px/mm"
        )
        return fallback_px_per_mm

    def _detect_scale_from_rulers(self, image: np.ndarray) -> Optional[float]:
        """
        Intenta detectar la escala analizando las marcas laterales de cm
        (líneas horizontales cortas en el borde izquierdo de la imagen).

        Returns:
            float px/mm si se detecta, None si no.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        # Analizar franja izquierda (primeros 40px donde están las marcas de escala)
        ruler_strip = gray[:, :40]

        # Binarizar
        _, binary = cv2.threshold(ruler_strip, 180, 255, cv2.THRESH_BINARY)

        # Perfil horizontal de la franja: picos = marcas de escala
        profile = np.sum(binary, axis=1).astype(np.float32)

        # Suavizar
        smoothed = cv2.GaussianBlur(profile.reshape(-1, 1), (5, 1), 0).flatten()

        # Detectar picos
        peaks = []
        for i in range(1, len(smoothed) - 1):
            if smoothed[i] > smoothed[i-1] and smoothed[i] > smoothed[i+1] and smoothed[i] > 5:
                peaks.append(i)

        if len(peaks) < 2:
            return None

        # Distancia media entre marcas consecutivas (cada marca = 1 cm = 10 mm)
        gaps = [peaks[i+1] - peaks[i] for i in range(len(peaks) - 1)]
        median_gap_px = float(np.median(gaps))

        if median_gap_px < 5:
            return None

        px_per_mm = median_gap_px / 10.0  # 1 cm = 10 mm
        return px_per_mm


# Instancia singleton
epss_service = EPSSProcessingService()