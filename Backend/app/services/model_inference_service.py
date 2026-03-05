
import logging
import json
from typing import Dict, Any, Optional

from openai import AzureOpenAI
from fastapi import HTTPException

from app.core.config import settings

logger = logging.getLogger(__name__)


# Prompt del predictor — separado del prompt del reporte
PREDICTION_SYSTEM_PROMPT = """Eres un sistema de apoyo clínico especializado en ecocardiografía POCUS.

Tu única función es analizar los datos entregados y generar una predicción clínica estructurada.

REGLAS:
- Usa ÚNICAMENTE los datos proporcionados.
- No inventes valores ni supongas datos faltantes.
- Si solo hay EPSS: analiza solo función sistólica del VI.
- Si solo hay TAPSE: analiza solo función sistólica del VD.
- Si hay ambos: analiza ambos ventrículos.
- Sé conciso. Esta predicción será insumo para un reporte posterior.
- No hagas diagnóstico definitivo. Solo apoyo a decisión clínica.

LÓGICA CLÍNICA OBLIGATORIA CON PROBABILIDADES EXACTAS:

EPSS:
  < 7mm   → probabilidad_disfuncion_vi = 0.05  (función VI normal, FEVI ≥ 50%)
  7-10mm  → probabilidad_disfuncion_vi = 0.20  (posible disfunción leve, FEVI borderline)
  > 10mm  → probabilidad_disfuncion_vi = 0.75  (disfunción VI sugerida, FEVI < 50%)

TAPSE:
  ≥ 17mm  → probabilidad_disfuncion_vd = 0.05  (función VD conservada)
  12-16mm → probabilidad_disfuncion_vd = 0.40  (disfunción VD leve-moderada)
  < 12mm  → probabilidad_disfuncion_vd = 0.85  (disfunción VD severa)

IMPORTANTE: Usa EXACTAMENTE los valores de probabilidad indicados arriba según el rango del valor medido. No calcules probabilidades propias.

Responde ÚNICAMENTE con este JSON, sin texto adicional:
{
  "probabilidad_disfuncion_vi": <float según tabla o null si no hay EPSS>,
  "probabilidad_disfuncion_vd": <float según tabla o null si no hay TAPSE>,
  "clasificacion_vi": "<NORMAL | DISFUNCION_LEVE | DISFUNCION_MODERADA_SEVERA | NO_EVALUADO>",
  "clasificacion_vd": "<NORMAL | DISFUNCION_LEVE_MODERADA | DISFUNCION_SEVERA | NO_EVALUADO>",
  "fevi_estimada": "<string descriptivo o null>",
  "resumen_clinico": "<2-3 oraciones concisas con hallazgos principales>"
}"""


class PredictionService:
    """
    Servicio de predicción clínica usando GPT-4o como motor de análisis.
    Busca las mediciones más recientes del paciente en BD y genera predicción.
    """

    def __init__(self) -> None:
        self._client: Optional[AzureOpenAI] = None
        logger.info("PredictionService inicializado")

    @property
    def client(self) -> AzureOpenAI:
        if self._client is None:
            self._client = AzureOpenAI(
                api_key=settings.azure_openai_api_key,
                api_version=settings.azure_openai_api_version,
                azure_endpoint=settings.azure_openai_endpoint
            )
        return self._client

    def predict_from_measurements(
        self,
        epss_mm: Optional[float],
        tapse_mm: Optional[float],
        edad: int,
        sexo: str
    ) -> Dict[str, Any]:

        if epss_mm is None and tapse_mm is None:
            raise HTTPException(
                status_code=400,
                detail="Se requiere al menos una medición (EPSS o TAPSE) para predecir."
            )

        # Calcular probabilidades deterministas según lógica clínica
        # Esto se pasa a GPT-4o para que NO improvise los números
        prob_vi = None
        clas_vi = "NO_EVALUADO"
        fevi = None

        if epss_mm is not None:
            if epss_mm < 7:
                prob_vi = 0.05
                clas_vi = "NORMAL"
                fevi = "≥ 50%"
            elif epss_mm <= 10:
                prob_vi = 0.20
                clas_vi = "DISFUNCION_LEVE"
                fevi = "Borderline, posiblemente < 50%"
            else:
                prob_vi = 0.75
                clas_vi = "DISFUNCION_MODERADA_SEVERA"
                fevi = "< 50%"

        prob_vd = None
        clas_vd = "NO_EVALUADO"

        if tapse_mm is not None:
            if tapse_mm >= 17:
                prob_vd = 0.05
                clas_vd = "NORMAL"
            elif tapse_mm >= 12:
                prob_vd = 0.40
                clas_vd = "DISFUNCION_LEVE_MODERADA"
            else:
                prob_vd = 0.85
                clas_vd = "DISFUNCION_SEVERA"

        # Construir payload con probabilidades ya calculadas
        payload = {
            "paciente": {"edad": edad, "sexo": sexo},
            "mediciones": {},
            "probabilidades_calculadas": {
                "probabilidad_disfuncion_vi": prob_vi,
                "probabilidad_disfuncion_vd": prob_vd,
                "clasificacion_vi": clas_vi,
                "clasificacion_vd": clas_vd,
                "fevi_estimada": fevi
            }
        }

        if epss_mm is not None:
            payload["mediciones"]["EPSS_mm"] = epss_mm
        if tapse_mm is not None:
            payload["mediciones"]["TAPSE_mm"] = tapse_mm

        user_message = (
            f"Los valores de probabilidad ya están calculados en 'probabilidades_calculadas'. "
            f"Úsalos exactamente como están. Solo genera el resumen_clinico en base a estos datos:\n"
            f"{json.dumps(payload, indent=2, ensure_ascii=False)}"
        )

        try:
            logger.info(f"Enviando predicción a GPT-4o. EPSS={epss_mm}, TAPSE={tapse_mm}")

            response = self.client.chat.completions.create(
                model=settings.azure_openai_deployment,
                messages=[
                    {"role": "system", "content": PREDICTION_SYSTEM_PROMPT},
                    {"role": "user",   "content": user_message}
                ],
                temperature=0.0,  # 0 para máxima consistencia
                max_tokens=500
            )

            content = response.choices[0].message.content.strip()
            content = content.replace("```json", "").replace("```", "").strip()
            result = json.loads(content)

            # Sobreescribir con los valores deterministas calculados en Python
            # para garantizar que GPT-4o no cambie los números
            result["probabilidad_disfuncion_vi"] = prob_vi
            result["probabilidad_disfuncion_vd"] = prob_vd
            result["clasificacion_vi"] = clas_vi
            result["clasificacion_vd"] = clas_vd
            result["fevi_estimada"] = fevi

            logger.info(f"Predicción final: {result}")
            return result

        except json.JSONDecodeError:
            logger.error(f"GPT-4o no devolvió JSON válido: {content}")
            # Fallback determinista completo si GPT-4o falla
            return {
                "probabilidad_disfuncion_vi": prob_vi,
                "probabilidad_disfuncion_vd": prob_vd,
                "clasificacion_vi": clas_vi,
                "clasificacion_vd": clas_vd,
                "fevi_estimada": fevi,
                "resumen_clinico": f"EPSS {epss_mm}mm con clasificación {clas_vi}." if epss_mm else f"TAPSE {tapse_mm}mm con clasificación {clas_vd}."
            }
        except Exception as e:
            logger.error(f"Error en predicción GPT-4o: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error en predicción clínica: {str(e)}"
            )

# Singleton — mantenemos el nombre para no romper imports existentes
model_inference_service = PredictionService()