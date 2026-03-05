"""
API package initialization
"""

from app.api.routes_upload import router as upload_router
from app.api.routes_process import router as process_router
from app.api.routes_predict import router as predict_router
from app.api.routes_report import router as report_router
from app.api.routes_chat import router as chat_router

__all__ = [
    "upload_router",
    "process_router",
    "predict_router",
    "report_router",
    "chat_router"
]
