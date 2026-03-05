"""
Servicio de Azure Blob Storage para almacenamiento de imágenes.
"""

import logging
import uuid
from io import BytesIO
from typing import Optional, Tuple
from datetime import datetime

from azure.storage.blob import BlobServiceClient, BlobClient, ContainerClient
from fastapi import HTTPException, UploadFile

from app.core.config import settings
from app.core.security import generate_secure_filename

# Logger
logger = logging.getLogger(__name__)


class BlobService:
    """
    Servicio para operaciones con Azure Blob Storage.
    Maneja upload, download y eliminación de imágenes.
    """
    
    def __init__(self) -> None:
        """
        Inicializa el servicio de Blob.
        """
        self._blob_service_client: Optional[BlobServiceClient] = None
        self._container_client: Optional[ContainerClient] = None
        self._connection_string = settings.azure_storage_connection_string
        self._container_name = settings.azure_storage_container
    
    @property
    def blob_service_client(self) -> BlobServiceClient:
        """Retorna el cliente de Blob Service."""
        if self._blob_service_client is None:
            self._blob_service_client = BlobServiceClient.from_connection_string(
                self._connection_string
            )
        return self._blob_service_client
    
    @property
    def container_client(self) -> ContainerClient:
        """Retorna el cliente del contenedor."""
        if self._container_client is None:
            self._container_client = self.blob_service_client.get_container_client(
                self._container_name
            )
        return self._container_client
    
    def _ensure_container_exists(self) -> None:
        """
        Asegura que el contenedor existe.
        Si no existe, lo crea.
        """
        try:
            if not self.container_client.exists():
                self.container_client.create_container()
                logger.info(f"Contenedor '{self._container_name}' creado")
        except Exception as e:
            logger.error(f"Error al verificar/crear contenedor: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al configurar almacenamiento: {str(e)}"
            )
    
    async def upload_image(
        self,
        file: UploadFile,
        patient_id: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Sube una imagen al Blob Storage.
        
        Args:
            file: Archivo a subir
            patient_id: ID opcional del paciente para organizar
            
        Returns:
            Tuple[str, str]: (URL pública del blob, nombre del archivo)
            
        Raises:
            HTTPException: Si hay error al subir
        """
        # Validar tipo de archivo
        if file.content_type not in ["image/jpeg", "image/jpg", "image/png"]:
            raise HTTPException(
                status_code=400,
                detail="Tipo de archivo no válido. Solo se acepta JPEG o PNG"
            )
        
        # Generar nombre seguro
        original_filename = file.filename or "image.jpg"
        secure_filename = generate_secure_filename(original_filename)
        
        # Agregar prefijo de paciente si existe
        if patient_id:
            blob_name = f"{patient_id}/{secure_filename}"
        else:
            blob_name = secure_filename
        
        try:
            # Asegurar que el contenedor existe
            self._ensure_container_exists()
            
            # Leer contenido del archivo
            content = await file.read()
            
            # Obtener cliente del blob
            blob_client = self.blob_service_client.get_blob_client(
                container=self._container_name,
                blob=blob_name
            )
            
            # Subir archivo
            blob_client.upload_blob(content, overwrite=True)
            
            # Obtener URL
            blob_url = blob_client.url
            
            logger.info(f"Imagen subida exitosamente: {blob_url}")
            
            return blob_url, secure_filename
            
        except Exception as e:
            logger.error(f"Error al subir imagen: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al subir imagen: {str(e)}"
            )
    
    def download_image(self, blob_url: str) -> bytes:
        """
        Descarga una imagen desde Blob Storage parseando la URL.
        
        Args:
            blob_url: URL completa del blob
            
        Returns:
            bytes: Contenido de la imagen
        """
        try:
            # Parsear la URL para extraer el nombre del blob
            # Formato: https://<account>.blob.core.windows.net/<container>/<blob_name>
            from urllib.parse import urlparse
            parsed = urlparse(blob_url)
            
            # El path es /<container>/<blob_name>
            # Removemos el primer "/" y separamos container del resto
            path_parts = parsed.path.lstrip("/").split("/", 1)
            
            if len(path_parts) < 2:
                raise ValueError(f"URL de blob inválida: {blob_url}")
            
            blob_name = path_parts[1]  # todo lo que viene después del container
            
            blob_client = self.blob_service_client.get_blob_client(
                container=self._container_name,
                blob=blob_name
            )
            
            download = blob_client.download_blob()
            content = download.readall()
            
            logger.info(f"Imagen descargada exitosamente: {blob_name} ({len(content)} bytes)")
            return content
            
        except Exception as e:
            logger.error(f"Error al descargar imagen: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al descargar imagen: {str(e)}"
            )
    
    def delete_image(self, blob_url: str) -> bool:
        """
        Elimina una imagen del Blob Storage.
        """
        try:
            from urllib.parse import urlparse
            parsed = urlparse(blob_url)
            path_parts = parsed.path.lstrip("/").split("/", 1)
            
            if len(path_parts) < 2:
                raise ValueError(f"URL de blob inválida: {blob_url}")
            
            blob_name = path_parts[1]
            
            blob_client = self.blob_service_client.get_blob_client(
                container=self._container_name,
                blob=blob_name
            )
            blob_client.delete_blob()
            
            logger.info(f"Imagen eliminada: {blob_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error al eliminar imagen: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error al eliminar imagen: {str(e)}"
            )
    
    def get_blob_url(self, blob_name: str) -> str:
        """
        Genera la URL completa de un blob.
        
        Args:
            blob_name: Nombre del blob
            
        Returns:
            str: URL completa
        """
        return f"{self.blob_service_client.url}/{self._container_name}/{blob_name}"


# Instancia singleton del servicio
blob_service = BlobService()
