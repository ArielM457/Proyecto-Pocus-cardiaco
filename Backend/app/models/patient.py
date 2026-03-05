"""
Modelo de Paciente para SQLAlchemy.
Tabla: patients
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Patient(Base):
    """
    Modelo de paciente en la base de datos.
    Almacena información demográfica básica del paciente.
    """
    
    __tablename__ = "patients"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Demographics
    nombre = Column(String(100), nullable=False)
    edad = Column(Integer, nullable=False)
    sexo = Column(String(20), nullable=False)  # Masculino, Femenino, Otro
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    measurements = relationship("Measurement", back_populates="patient", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Patient(id={self.id}, nombre={self.nombre}, edad={self.edad})>"
    
    @property
    def sexo_display(self) -> str:
        """Retorna el sexo formateado para display."""
        return self.sexo
    
    def to_dict(self) -> dict:
        """Convierte el modelo a diccionario."""
        return {
            "id": str(self.id),
            "nombre": self.nombre,
            "edad": self.edad,
            "sexo": self.sexo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
