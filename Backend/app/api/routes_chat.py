"""
Rutas API para chat clínico con IA.
POST /chat
"""

import logging
from typing import List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.clinical_chat_service import clinical_chat_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
    responses={
        400: {"description": "Solicitud inválida"},
        500: {"description": "Error interno del servidor"}
    }
)


class ChatMessage(BaseModel):
    role: str   # "user" o "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []
    tipo_medicion: str  # "epss" o "tapse"


class ChatResponse(BaseModel):
    success: bool
    reply: str
    history: List[ChatMessage]


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Chat clínico con IA basado en literatura médica validada.
    Mantiene el historial de conversación para no perder contexto.
    """
    if request.tipo_medicion not in ("epss", "tapse"):
        raise HTTPException(
            status_code=400,
            detail="tipo_medicion debe ser 'epss' o 'tapse'"
        )

    try:
        reply = clinical_chat_service.chat(
            message=request.message,
            history=[m.model_dump() for m in request.history],
            tipo_medicion=request.tipo_medicion
        )

        # Construir historial actualizado
        updated_history = list(request.history) + [
            ChatMessage(role="user", content=request.message),
            ChatMessage(role="assistant", content=reply)
        ]

        return ChatResponse(
            success=True,
            reply=reply,
            history=updated_history
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error en chat: {e}")
        raise HTTPException(status_code=500, detail=f"Error en chat: {str(e)}")