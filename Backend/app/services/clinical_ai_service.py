"""
Servicio de IA Clínica con Azure OpenAI GPT-4o.
Genera reportes clínicos estructurados basados en las mediciones.
"""

import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime
from uuid import UUID

from openai import AzureOpenAI
from fastapi import HTTPException

from app.core.config import settings
from app.models.patient import Patient
from app.models.measurement import Measurement

# Logger
logger = logging.getLogger(__name__)


# System Prompt - Constante
CLINICAL_SYSTEM_PROMPT = """Eres un asistente clínico especializado en ecocardiografía POCUS.

Tu función es generar reportes clínicos estructurados basados ÚNICAMENTE en los datos entregados.

REGLAS CRÍTICAS:
- NO inventes información ni valores no proporcionados.
- Si un dato no está disponible, escribe: "Dato no disponible".
- Si solo hay EPSS: analiza solo función sistólica del VI. NO menciones TAPSE ni VD.
- Si solo hay TAPSE: analiza solo función sistólica del VD. NO menciones EPSS ni VI.
- Si hay ambos: analiza ambos ventrículos.
- No reemplazas juicio médico ni das diagnóstico definitivo.
- Solo apoyo a decisión clínica.
- Usa lenguaje médico clínico profesional. NUNCA uses nombres de variables internas como "DISFUNCION_LEVE" o "NORMAL". Usa frases clínicas reales.

LÓGICA CLÍNICA OBLIGATORIA PARA EL REPORTE:

EPSS:
  < 7mm   → "Función sistólica del ventrículo izquierdo conservada. FEVI estimada ≥ 50%."
  7-10mm  → "Posible disfunción sistólica leve del ventrículo izquierdo. FEVI estimada en rango borderline, posiblemente < 50%. Se recomienda correlación con ecocardiograma formal."
  > 10mm  → "Disfunción sistólica del ventrículo izquierdo sugerida. FEVI estimada < 50%. Alta probabilidad de disfunción ventricular izquierda significativa."

TAPSE:
  ≥ 17mm  → "Función sistólica del ventrículo derecho conservada."
  12-16mm → "Disfunción sistólica leve a moderada del ventrículo derecho. Se sugiere evaluación complementaria."
  < 12mm  → "Disfunción sistólica severa del ventrículo derecho. Requiere evaluación urgente por cardiología."

FORMATO DE RESPUESTA OBLIGATORIO:
Responde ÚNICAMENTE con un JSON válido con exactamente estas 7 claves, sin texto adicional fuera del JSON:
{
  "datos_generales": "...",
  "mediciones_derivadas": "...",
  "interpretacion": "...",
  "probabilidad_dvi": "...",
  "estratificacion_riesgo": "...",
  "recomendaciones": "...",
  "nota_limitacion": "..."
}"""

class ClinicalAIService:
    """
    Servicio para generación de reportes clínicos usando Azure OpenAI.
    """
    
    def __init__(self) -> None:
        """Inicializa el servicio de IA clínica."""
        self._client = None
        self._deployment = settings.azure_openai_deployment
        self._temperature = settings.openai_temperature
        self._max_tokens = settings.openai_max_tokens
        self._api_version = settings.azure_openai_api_version
    
    @property
    def client(self) -> AzureOpenAI:
        """Inicializa y retorna el cliente de Azure OpenAI."""
        if self._client is None:
            self._client = AzureOpenAI(
                api_key=settings.azure_openai_api_key,
                api_version=self._api_version,
                azure_endpoint=settings.azure_openai_endpoint
            )
        return self._client
    
    def _prepare_patient_data(
        self,
        patient: Patient,
        measurement: Measurement
    ) -> Dict[str, Any]:
        """
        Prepara los datos del paciente para enviar al modelo.
        
        Args:
            patient: Modelo del paciente
            measurement: Modelo de mediciones
            
        Returns:
            Dict con los datos estructurados
        """
        return {
            "patient_id": str(patient.id),
            "edad": patient.edad,
            "sexo": patient.sexo,
            "mediciones": {
                "EPSS_mm": measurement.epss_mm,
                "TAPSE_mm": measurement.tapse_mm,
                "Relacion_VD_VI": measurement.vd_vi_ratio,
                "Diametro_VI_mm": measurement.vi_diameter_mm
            },
            "modelo_predictivo": {
                "probabilidad_DVI": measurement.dvi_probability,
                "umbral_clasificacion": 0.5
            }
        }
    
    def _build_report_prompt(self, patient_data: Dict[str, Any], template: str = "TEMPLATE_A") -> str:
        
        epss = patient_data.get("mediciones", {}).get("EPSS_mm")
        tapse = patient_data.get("mediciones", {}).get("TAPSE_mm")
        edad = patient_data.get("edad", "No disponible")
        sexo = patient_data.get("sexo", "No disponible")
        prob = patient_data.get("prediccion", {}).get("probabilidad_disfuncion_vi")

        # Construir interpretación clínica guiada para que la IA no improvise
        interpretacion_guia = []
        if epss is not None:
            if epss < 7:
                interpretacion_guia.append(f"EPSS {epss}mm: función sistólica VI conservada, FEVI estimada ≥ 50%.")
            elif epss <= 10:
                interpretacion_guia.append(f"EPSS {epss}mm: posible disfunción sistólica leve del VI, FEVI borderline posiblemente < 50%.")
            else:
                interpretacion_guia.append(f"EPSS {epss}mm: disfunción sistólica del VI sugerida, FEVI estimada < 50%.")

        if tapse is not None:
            if tapse >= 17:
                interpretacion_guia.append(f"TAPSE {tapse}mm: función sistólica VD conservada.")
            elif tapse >= 12:
                interpretacion_guia.append(f"TAPSE {tapse}mm: disfunción sistólica leve a moderada del VD.")
            else:
                interpretacion_guia.append(f"TAPSE {tapse}mm: disfunción sistólica severa del VD.")

        prob_texto = f"{round(prob * 100)}%" if prob is not None else "No calculada"

        prompt = f"""Genera el reporte clínico POCUS en formato JSON con exactamente las 7 claves indicadas.

    DATOS DEL PACIENTE:
    - Edad: {edad} años
    - Sexo: {sexo}
    - EPSS: {epss if epss is not None else 'No medido'} mm
    - TAPSE: {tapse if tapse is not None else 'No medido'} mm
    - Probabilidad de disfunción VI: {prob_texto}

    INTERPRETACIÓN CLÍNICA VALIDADA (úsala exactamente en la sección interpretacion):
    {chr(10).join(interpretacion_guia) if interpretacion_guia else 'Sin mediciones disponibles.'}

    Instrucciones por sección:
    - datos_generales: edad, sexo, tipo de análisis realizado (EPSS y/o TAPSE).
    - mediciones_derivadas: valores numéricos exactos con unidades y su clasificación clínica en lenguaje médico (NO uses nombres de variables como DISFUNCION_LEVE).
    - interpretacion: usa la interpretación clínica validada de arriba, sin modificarla.
    - probabilidad_dvi: menciona la probabilidad calculada ({prob_texto}) y su significado clínico.
    - estratificacion_riesgo: bajo o alto riesgo con justificación basada en los valores.
    - recomendaciones: recomendaciones clínicas prudentes y específicas para estos hallazgos.
    - nota_limitacion: limitaciones del análisis automatizado POCUS."""

        return prompt
    
    def _parse_ai_response(self, response: str) -> Dict[str, str]:
        """
        Parsea la respuesta del modelo y la convierte en secciones estructuradas.
        
        Args:
            response: Respuesta raw del modelo
            
        Returns:
            Dict con las secciones del reporte
        """
        # Intentar parsear como JSON primero
        try:
            # Buscar si hay un JSON en la respuesta
            json_match = None
            for line in response.split('\n'):
                if line.strip().startswith('{'):
                    json_match = line
                    break
            
            if json_match:
                return json.loads(json_match)
        except:
            pass
        
        # Si no es JSON, parsear como texto estructurado
        sections = {}
        current_section = None
        current_content = []
        
        section_headers = [
            "1. Datos Generales",
            "2. Mediciones Derivadas del POCUS", 
            "3. Interpretación de Mediciones",
            "4. Probabilidad Estimada de DVI",
            "5. Estratificación de Riesgo",
            "6. Recomendaciones Clínicas",
            "7. Nota de Limitación"
        ]
        
        section_keys = [
            "datos_generales",
            "mediciones_derivadas", 
            "interpretacion",
            "probabilidad_dvi",
            "estratificacion_riesgo",
            "recomendaciones",
            "nota_limitacion"
        ]
        
        lines = response.split('\n')
        for line in lines:
            # Detectar inicio de sección
            for i, header in enumerate(section_headers):
                if header.lower() in line.lower():
                    # Guardar sección anterior
                    if current_section is not None and current_content:
                        sections[current_section] = '\n'.join(current_content).strip()
                    
                    current_section = section_keys[i]
                    current_content = []
                    break
            else:
                if current_section is not None:
                    current_content.append(line)
        
        # Guardar última sección
        if current_section is not None and current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        # Completar secciones faltantes con "Dato no disponible"
        for key in section_keys:
            if key not in sections:
                sections[key] = "Dato no disponible"
        
        return sections
    
    def generate_report(
        self,
        patient: Patient,
        measurement: Measurement,
        template: str = "TEMPLATE_A"
    ) -> Dict[str, Any]:
        """
        Genera un reporte clínico estructurado.
        
        Args:
            patient: Modelo del paciente
            measurement: Modelo de mediciones
            template: Plantilla de reporte a usar
            
        Returns:
            Dict con el reporte estructurado
            
        Raises:
            HTTPException: Si hay error al generar el reporte
        """
        try:
            # Validar que tenemos los datos necesarios
            if measurement.epss_mm is None or measurement.tapse_mm is None:
                raise HTTPException(
                    status_code=400,
                    detail="Se requieren todas las mediciones (EPSS, TAPSE) para generar el reporte"
                )
            
            # Preparar datos
            patient_data = self._prepare_patient_data(patient, measurement)
            
            # Construir prompt
            user_prompt = self._build_report_prompt(patient_data, template)
            
            # Llamar a Azure OpenAI
            logger.info(f"Generando reporte clínico para paciente {patient.id}")
            
            response = self.client.chat.completions.create(
                model=self._deployment,
                messages=[
                    {"role": "system", "content": CLINICAL_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self._temperature,
                max_tokens=self._max_tokens
            )
            
            # Extraer respuesta
            content = response.choices[0].message.content
            
            # Parsear respuesta
            report_sections = self._parse_ai_response(content)
            
            logger.info(f"Reporte generado exitosamente para paciente {patient.id}")
            
            return report_sections
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error al generar reporte: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al generar reporte clínico: {str(e)}"
            )
    
    def generate_report_simple(
        self,
        patient_data: Dict[str, Any],
        template: str = "TEMPLATE_A"
    ) -> Dict[str, str]:
        """
        Genera un reporte clínico a partir de datos simples (sin DB).
        
        Args:
            patient_data: Diccionario con datos del paciente y mediciones
            template: Plantilla de reporte a usar
            
        Returns:
            Dict con el reporte estructurado
        """
        try:
            # Construir prompt
            user_prompt = self._build_report_prompt(patient_data, template)
            
            # Llamar a Azure OpenAI
            logger.info("Generando reporte clínico simple")
            
            response = self.client.chat.completions.create(
                model=self._deployment,
                messages=[
                    {"role": "system", "content": CLINICAL_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self._temperature,
                max_tokens=self._max_tokens
            )
            
            # Extraer respuesta
            content = response.choices[0].message.content
            
            # Parsear respuesta
            report_sections = self._parse_ai_response(content)
            
            logger.info("Reporte simple generado exitosamente")
            
            return report_sections
            
        except Exception as e:
            logger.error(f"Error al generar reporte simple: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al generar reporte: {str(e)}"
            )


# Instancia singleton del servicio
clinical_ai_service = ClinicalAIService()
