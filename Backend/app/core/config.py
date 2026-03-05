"""
Configuración centralizada de la aplicación.
Carga variables de entorno y provee acceso a configuración.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Configuración de la aplicación.
    Lee variables de entorno del archivo .env
    """
    
    # Application
    app_env: str = "development"
    log_level: str = "INFO"
    
    # Database
    database_url: str = "postgresql://user:password@localhost:5432/pocus_db"
    
    # Azure OpenAI
    azure_openai_api_key: str
    azure_openai_endpoint: str
    azure_openai_deployment: str
    azure_openai_api_version: str = "2024-02-15-preview"
    
    # Azure Blob Storage
    azure_storage_connection_string: str
    azure_storage_container: str = "imagenes-pocus"
    
    # ML Model
    model_path: str = "app/ml/model.pkl"
    scaler_path: str = "app/ml/scaler.pkl"
    model_threshold: float = 0.5
    
    # Azure OpenAI Settings
    openai_temperature: float = 0.2
    openai_max_tokens: int = 2000
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Retorna instancia singleton de Settings.
    Evita recargar configuración en cada llamada.
    """
    return Settings()


# Instancia global de settings
settings = get_settings()
