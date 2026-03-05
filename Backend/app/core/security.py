"""
Utilidades de seguridad para la aplicación.
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional


def generate_secure_filename(original_filename: str) -> str:
    """
    Genera un nombre de archivo seguro usando hash.
    
    Args:
        original_filename: Nombre original del archivo
        
    Returns:
        str: Nombre de archivo seguro con extensión original
    """
    # Extraer extensión
    extension = original_filename.rsplit('.', 1)[-1].lower() if '.' in original_filename else 'jpg'
    
    # Generar hash único
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    random_token = secrets.token_hex(8)
    
    # Crear nombre seguro
    safe_name = f"pocus_{timestamp}_{random_token}.{extension}"
    
    return safe_name


def hash_string(value: str) -> str:
    """
    Genera hash SHA-256 de una cadena.
    
    Args:
        value: Cadena a hashear
        
    Returns:
        str: Hash en formato hexadecimal
    """
    return hashlib.sha256(value.encode()).hexdigest()


def sanitize_patient_id(patient_id: str) -> str:
    """
    Sanitiza el ID del paciente.
    
    Args:
        patient_id: ID del paciente
        
    Returns:
        str: ID sanitizado
    """
    # Remover caracteres especiales
    return ''.join(c for c in patient_id if c.isalnum() or c in '-_')


def is_valid_uuid(uuid_string: str) -> bool:
    """
    Valida si una cadena es un UUID válido.
    
    Args:
        uuid_string: Cadena a validar
        
    Returns:
        bool: True si es UUID válido
    """
    import uuid
    try:
        uuid.UUID(uuid_string)
        return True
    except (ValueError, AttributeError):
        return False
