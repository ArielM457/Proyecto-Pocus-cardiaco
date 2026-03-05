"""
Servicio de procesamiento de imágenes POCUS para medición de TAPSE.

TAPSE (Tricuspid Annular Plane Systolic Excursion):
  Desplazamiento longitudinal del anillo tricuspídeo hacia el ápex
  durante la sístole, medido en modo M.
  Representa la función sistólica del ventrículo derecho.

Clasificación clínica:
  ≥ 17mm  → Función sistólica VD NORMAL
  < 17mm  → Disfunción sistólica VD
"""

import logging
from typing import Optional, Dict, Any, List

import cv2
import numpy as np
from fastapi import HTTPException

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Clasificación clínica
# ──────────────────────────────────────────────

def classify_tapse(tapse_mm: float) -> Dict[str, Any]:
    """
    Clasifica el resultado TAPSE según criterios clínicos (ASE/EAE Guidelines).

    Args:
        tapse_mm: Valor TAPSE en milímetros

    Returns:
        dict con clasificación, interpretación y función VD estimada
    """
    if tapse_mm >= 17.0:
        return {
            "clasificacion": "NORMAL",
            "descripcion": "Función sistólica del ventrículo derecho normal",
            "funcion_vd": "Conservada",
            "severidad": 0
        }
    elif tapse_mm >= 12.0:
        return {
            "clasificacion": "DISFUNCION_LEVE_MODERADA",
            "descripcion": "Disfunción sistólica del ventrículo derecho leve a moderada",
            "funcion_vd": "Reducida",
            "severidad": 1
        }
    else:
        return {
            "clasificacion": "DISFUNCION_SEVERA",
            "descripcion": "Disfunción sistólica severa del ventrículo derecho",
            "funcion_vd": "Gravemente reducida",
            "severidad": 2
        }


# ──────────────────────────────────────────────
# Servicio principal
# ──────────────────────────────────────────────

class TAPSEProcessingService:
    """
    Servicio dedicado exclusivamente a la medición de TAPSE en imágenes
    de modo M ecocardiográfico.

    Estrategia dual:
      1. Con flechas blancas marcadas:
         detecta los extremos de las flechas verticales por análisis
         morfológico de elementos blancos alargados verticalmente.
      2. Sin marcadores:
         analiza el perfil de la curva brillante del anillo tricuspídeo
         y mide la excursión máxima (pico-a-valle) en un ciclo cardíaco.
    """

    # ── Parámetros de detección de flechas ──────────────────────────────
    # Umbral de brillo para considerar píxel blanco
    WHITE_THRESHOLD = 200
    # Longitud mínima de segmento vertical para ser considerado flecha
    MIN_ARROW_LENGTH_PX = 20
    # Ancho máximo de la flecha (es una línea delgada)
    MAX_ARROW_WIDTH_PX = 8

    # ── Parámetros de análisis automático ───────────────────────────────
    # Fracción central horizontal de la imagen a analizar
    ANALYSIS_ZONE_FRACTION = 0.6
    # Margen vertical para ignorar bordes con texto/escala
    MARGIN_FRACTION = 0.10

    def __init__(self) -> None:
        logger.info("TAPSEProcessingService inicializado")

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
        Pipeline completo de medición TAPSE.

        Args:
            image:               Imagen numpy BGR (modo M tricuspídeo)
            scale_mm_per_cm:     Milímetros reales por cada cm en la escala visual
            scale_pixels_per_cm: Píxeles que equivalen a 1 cm.
                                 Si es None, se detecta automáticamente.

        Returns:
            Dict con tapse_mm, clasificación clínica y metadatos de detección.
        """
        try:
            # 1. Resolver factor de escala
            px_per_mm = self._resolve_scale(image, scale_mm_per_cm, scale_pixels_per_cm)

            # 2. Intentar detección con flechas blancas
            result = self._detect_with_arrows(image, px_per_mm)

            # 3. Si no hay flechas, usar análisis automático de la curva
            if result is None:
                logger.info("No se detectaron flechas. Usando análisis automático.")
                result = self._detect_automatic(image, px_per_mm)

            if result is None:
                raise ValueError("No se pudo determinar el TAPSE en esta imagen.")

            # 4. Clasificar clínicamente
            result["clasificacion_clinica"] = classify_tapse(result["tapse_mm"])

            logger.info(
                f"TAPSE calculado: {result['tapse_mm']:.2f} mm "
                f"→ {result['clasificacion_clinica']['clasificacion']}"
            )
            return result

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error en TAPSEProcessingService.process: {e}")
            raise HTTPException(
                status_code=422,
                detail=f"Error al calcular TAPSE: {str(e)}"
            )

    # ────────────────────────────────────────────────────────────────────
    # Detección con flechas blancas
    # ────────────────────────────────────────────────────────────────────

    def _detect_with_arrows(
        self,
        image: np.ndarray,
        px_per_mm: float
    ) -> Optional[Dict[str, Any]]:
        """
        Detecta las flechas blancas verticales dibujadas en la imagen.
        Las flechas del TAPSE son dos segmentos verticales blancos
        que marcan el punto más alto y más bajo de la excursión.

        Estrategia:
          - Binarizar la imagen por umbral de brillo alto
          - Buscar componentes conectados verticalmente alargados
          - El rango Y entre el extremo superior e inferior = TAPSE en píxeles
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Binarizar agresivamente: solo píxeles muy brillantes (flechas blancas)
        _, binary = cv2.threshold(gray, self.WHITE_THRESHOLD, 255, cv2.THRESH_BINARY)

        # Eliminar el ECG (franja superior ~15% de la imagen suele contener ECG)
        h, w = binary.shape
        margin_top = int(h * self.MARGIN_FRACTION)
        binary[:margin_top, :] = 0
        binary[h - margin_top:, :] = 0

        # Análisis de componentes conectados
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            binary, connectivity=8
        )

        arrow_candidates: List[Dict[str, Any]] = []

        for i in range(1, num_labels):  # 0 es el fondo
            x      = stats[i, cv2.CC_STAT_LEFT]
            y      = stats[i, cv2.CC_STAT_TOP]
            width  = stats[i, cv2.CC_STAT_WIDTH]
            height = stats[i, cv2.CC_STAT_HEIGHT]
            area   = stats[i, cv2.CC_STAT_AREA]

            # Filtrar por forma: debe ser alargado verticalmente y delgado
            if (
                height >= self.MIN_ARROW_LENGTH_PX
                and width <= self.MAX_ARROW_WIDTH_PX
                and height > width * 2
            ):
                arrow_candidates.append({
                    "y_top":    y,
                    "y_bottom": y + height,
                    "x_center": x + width // 2,
                    "height":   height
                })

        logger.debug(f"Candidatos a flecha encontrados: {len(arrow_candidates)}")

        if len(arrow_candidates) < 1:
            return None

        # Tomar el rango vertical total de todos los candidatos
        # (la flecha del TAPSE puede ser un solo segmento con punta y cola)
        all_y_top    = min(c["y_top"]    for c in arrow_candidates)
        all_y_bottom = max(c["y_bottom"] for c in arrow_candidates)

        distance_px = all_y_bottom - all_y_top
        if distance_px < self.MIN_ARROW_LENGTH_PX:
            return None

        tapse_mm = distance_px / px_per_mm

        return {
            "tapse_mm":           round(tapse_mm, 2),
            "metodo_deteccion":   "flechas_blancas",
            "distancia_pixels":   round(distance_px, 1),
            "punto_superior_y":   all_y_top,
            "punto_inferior_y":   all_y_bottom,
            "num_segmentos":      len(arrow_candidates),
            "px_per_mm":          round(px_per_mm, 4)
        }

    # ────────────────────────────────────────────────────────────────────
    # Detección automática (sin marcadores)
    # ────────────────────────────────────────────────────────────────────

    def _detect_automatic(
        self,
        image: np.ndarray,
        px_per_mm: float
    ) -> Optional[Dict[str, Any]]:
        """
        Analiza la curva brillante del anillo tricuspídeo en el modo M.

        El anillo tricuspídeo aparece como la estructura más brillante
        y con mayor excursión vertical en la imagen.

        Estrategia:
          1. Para cada columna de la zona central, encontrar la fila
             con mayor intensidad → traza la curva del anillo.
          2. Medir la excursión pico-a-valle de esa curva.
          3. El TAPSE = diferencia entre el punto más alto y más bajo
             de la curva (en mm).
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        # Descartar márgenes con texto/escala
        margin_v = int(h * self.MARGIN_FRACTION)
        margin_h = int(w * (1 - self.ANALYSIS_ZONE_FRACTION) / 2)

        roi = gray[margin_v:h - margin_v, margin_h:w - margin_h]
        roi_h, roi_w = roi.shape

        # Suavizar para reducir ruido
        blurred = cv2.GaussianBlur(roi, (5, 5), 0)

        # Para cada columna, encontrar la fila con mayor intensidad
        # → esto traza el recorrido de la estructura más brillante (anillo)
        curve_y = np.argmax(blurred, axis=0).astype(np.float32)

        # Suavizar la curva temporalmente para eliminar outliers
        curve_smooth = cv2.GaussianBlur(
            curve_y.reshape(1, -1), (1, 31), 0
        ).flatten()

        # Excursión máxima = rango pico-a-valle de la curva
        y_min = float(np.min(curve_smooth))   # punto más alto (menor Y = más arriba)
        y_max = float(np.max(curve_smooth))   # punto más bajo (mayor Y = más abajo)

        distance_px = y_max - y_min

        if distance_px < 5:
            logger.warning("Excursión automática muy pequeña, posible error de detección")
            return None

        tapse_mm = distance_px / px_per_mm

        # Coordenadas en imagen original (ajustando por márgenes)
        return {
            "tapse_mm":         round(tapse_mm, 2),
            "metodo_deteccion": "analisis_automatico_curva",
            "distancia_pixels": round(distance_px, 1),
            "punto_superior_y": round(y_min + margin_v, 1),
            "punto_inferior_y": round(y_max + margin_v, 1),
            "px_per_mm":        round(px_per_mm, 4)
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
        Intenta en orden: parámetro explícito → detección de regla → fallback.
        """
        if scale_pixels_per_cm is not None:
            return scale_pixels_per_cm / scale_mm_per_cm

        detected = self._detect_scale_from_rulers(image)
        if detected is not None:
            logger.info(f"Escala detectada: {detected:.3f} px/mm")
            return detected

        # Fallback: modo M tricuspídeo suele cubrir ~6 cm de profundidad
        h = image.shape[0]
        fallback = h / (6.0 * scale_mm_per_cm)
        logger.warning(f"Escala no detectada. Fallback: {fallback:.3f} px/mm")
        return fallback

    def _detect_scale_from_rulers(self, image: np.ndarray) -> Optional[float]:
        """
        Detecta la escala analizando las marcas de cm en el borde izquierdo.
        Cada intervalo entre marcas = 1 cm = 10 mm.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, _ = gray.shape

        # Franja izquierda donde están las marcas de escala
        ruler_strip = gray[:, :40]
        _, binary = cv2.threshold(ruler_strip, 180, 255, cv2.THRESH_BINARY)

        profile  = np.sum(binary, axis=1).astype(np.float32)
        smoothed = cv2.GaussianBlur(
            profile.reshape(-1, 1), (5, 1), 0
        ).flatten()

        # Detectar picos en el perfil
        peaks = [
            i for i in range(1, len(smoothed) - 1)
            if smoothed[i] > smoothed[i-1]
            and smoothed[i] > smoothed[i+1]
            and smoothed[i] > 5
        ]

        if len(peaks) < 2:
            return None

        gaps = [peaks[i+1] - peaks[i] for i in range(len(peaks) - 1)]
        median_gap_px = float(np.median(gaps))

        if median_gap_px < 5:
            return None

        return median_gap_px / 10.0  # px por mm


# Instancia singleton
tapse_service = TAPSEProcessingService()