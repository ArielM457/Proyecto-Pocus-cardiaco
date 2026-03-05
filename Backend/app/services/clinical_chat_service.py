"""
Servicio de chat clínico con IA.
Descarga el documento de referencia desde Blob y lo usa como contexto.
"""

import logging
from typing import List, Dict, Optional
from openai import AzureOpenAI
from fastapi import HTTPException
from app.core.config import settings
from app.services.blob_service import blob_service

logger = logging.getLogger(__name__)

# Nombres de los documentos en Blob Storage (raíz del contenedor)
DOCUMENT_BLOB_NAMES = {
    "epss":  "documento_epss",
    "tapse": "documento_tapse"
}

CHAT_SYSTEM_PROMPT = """Eres un asistente clínico especializado en ecocardiografía POCUS, específicamente en las técnicas EPSS y TAPSE.

Tienes acceso a literatura médica validada que se te proporciona como contexto.

REGLAS ESTRICTAS:
- Responde ÚNICAMENTE basándote en el documento de referencia proporcionado y en conocimiento médico establecido sobre EPSS y TAPSE.
- Si la pregunta no puede ser respondida con certeza desde el documento o conocimiento validado, responde exactamente: "No cuento con información validada suficiente para responder esa pregunta con certeza."
- NO inventes valores, estudios, ni conclusiones.
- NO respondas preguntas fuera del área de ecocardiografía POCUS / función cardíaca.
- Usa lenguaje médico claro pero accesible.
- Sé conciso. Respuestas de 2-4 oraciones salvo que se requiera más detalle.
- Si el usuario pregunta por el paciente actual, usa los datos del reporte si están disponibles en el contexto."""


class ClinicalChatService:
    """
    Servicio de chat clínico con contexto de documento médico.
    """

    def __init__(self) -> None:
        self._client: Optional[AzureOpenAI] = None
        # Cache de documentos para no descargar en cada mensaje
        self._document_cache: Dict[str, str] = {}
        logger.info("ClinicalChatService inicializado")

    @property
    def client(self) -> AzureOpenAI:
        if self._client is None:
            self._client = AzureOpenAI(
                api_key=settings.azure_openai_api_key,
                api_version=settings.azure_openai_api_version,
                azure_endpoint=settings.azure_openai_endpoint
            )
        return self._client

    def _get_document(self, tipo_medicion: str) -> str:
        """
        Descarga el documento desde Blob Storage.
        Usa caché para no repetir la descarga en cada mensaje.
        """
        if tipo_medicion in self._document_cache:
            return self._document_cache[tipo_medicion]

        blob_name = DOCUMENT_BLOB_NAMES.get(tipo_medicion)
        if not blob_name:
            return ""

        try:
            # Construir URL del documento
            blob_url = blob_service.get_blob_url(blob_name)
            content_bytes = blob_service.download_image(blob_url)

            # Decodificar como texto (es PDF o TXT)
            try:
                text = content_bytes.decode("utf-8")
            except UnicodeDecodeError:
                text = content_bytes.decode("latin-1")

            self._document_cache[tipo_medicion] = text
            logger.info(f"Documento '{blob_name}' cargado ({len(text)} chars)")
            return text

        except Exception as e:
            logger.warning(f"No se pudo cargar documento '{blob_name}': {e}")
            return ""

    def chat(
        self,
        message: str,
        history: List[Dict[str, str]],
        tipo_medicion: str
    ) -> str:
        """
        Procesa un mensaje del usuario manteniendo el historial completo.

        Args:
            message:        Mensaje actual del usuario
            history:        Lista de mensajes anteriores [{"role": ..., "content": ...}]
            tipo_medicion:  "epss" o "tapse"

        Returns:
            str: Respuesta de la IA
        """
        # Obtener documento de referencia
        document_text = self._get_document(tipo_medicion)

        # Construir system prompt con documento
        system_content = CHAT_SYSTEM_PROMPT
        if document_text:
            system_content += f"\n\n---\nDOCUMENTO DE REFERENCIA ({tipo_medicion.upper()}):\n{document_text[:8000]}\n---"
        else:
            system_content += "\n\nNota: No se pudo cargar el documento de referencia. Responde solo con conocimiento médico validado."

        # Construir mensajes: system + historial + mensaje actual
        messages = [{"role": "system", "content": system_content}]
        messages.extend(history)
        messages.append({"role": "user", "content": message})

        try:
            response = self.client.chat.completions.create(
                model=settings.azure_openai_deployment,
                messages=messages,
                temperature=0.1,
                max_tokens=600
            )

            reply = response.choices[0].message.content.strip()
            logger.info(f"Chat reply generado ({len(reply)} chars)")
            return reply

        except Exception as e:
            logger.error(f"Error en GPT-4o chat: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al generar respuesta: {str(e)}"
            )


# Singleton
clinical_chat_service = ClinicalChatService()