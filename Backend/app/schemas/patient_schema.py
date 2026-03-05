"""
Schemas Pydantic para validación de datos de Paciente.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator


class PatientBase(BaseModel):
    """
    Schema base para paciente.
    Define los campos comunes y validaciones.
    """
    
    nombre: str = Field(..., min_length=1, max_length=100, description="Nombre completo del paciente")
    edad: int = Field(..., ge=0, le=150, description="Edad del paciente en años")
    sexo: str = Field(..., description="Sexo del paciente")
    
    @field_validator("sexo")
    @classmethod
    def validate_sexo(cls, v: str) -> str:
        """
        Valida que el sexo sea uno de los valores permitidos.
        """
        valid_values = ["Masculino", "Femenino", "Otro"]
        if v not in valid_values:
            raise ValueError(f"El sexo debe ser uno de: {', '.join(valid_values)}")
        return v


class PatientCreate(PatientBase):
    """
    Schema para crear un nuevo paciente.
    """
    pass


class PatientUpdate(BaseModel):
    """
    Schema para actualizar un paciente existente.
    Todos los campos son opcionales.
    """
    
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    edad: Optional[int] = Field(None, ge=0, le=150)
    sexo: Optional[str] = None
    
    @field_validator("sexo")
    @classmethod
    def validate_sexo(cls, v: Optional[str]) -> Optional[str]:
        """
        Valida que el sexo sea uno de los valores permitidos.
        """
        if v is not None:
            valid_values = ["Masculino", "Femenino", "Otro"]
            if v not in valid_values:
                raise ValueError(f"El sexo debe ser uno de: {', '.join(valid_values)}")
        return v


class PatientResponse(PatientBase):
    """
    Schema para respuesta de paciente.
    Incluye ID y timestamps.
    """
    
    id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = {"from_attributes": True}
    
    def to_dict(self) -> dict:
        """Convierte a diccionario."""
        return {
            "id": str(self.id),
            "nombre": self.nombre,
            "edad": self.edad,
            "sexo": self.sexo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
