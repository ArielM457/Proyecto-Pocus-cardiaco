"""
Configuración de Base de Datos con SQLAlchemy.
Manejo de conexiones y sesiones.
"""

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from sqlalchemy.pool import NullPool
from pydantic import BaseModel

from app.core.config import settings

# Engine de SQLAlchemy
# NullPool usado para Serverless/Functions
# Para producción usar Pool con QueuePool
engine = create_engine(
    settings.database_url,
    poolclass=NullPool if settings.app_env == "development" else None,
    echo=settings.app_env == "development",
    future=True
)

# SessionLocal factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

# Base declarative para modelos
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Generador de sesiones de base de datos.
    Usado como dependencia en FastAPI.
    
    Yields:
        Session: Sesión de SQLAlchemy
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Inicializa la base de datos.
    Crea todas las tablas si no existen.
    """
    from app.models import patient, measurement
    Base.metadata.create_all(bind=engine)
