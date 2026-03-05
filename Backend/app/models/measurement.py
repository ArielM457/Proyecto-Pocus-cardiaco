"""
Modelo de Mediciones para SQLAlchemy.
Tabla: measurements
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Measurement(Base):
    """
    Modelo de mediciones en la base de datos.
    Almacena las métricas extraídas de las imágenes POCUS.
    """
    
    __tablename__ = "measurements"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign Key to Patient
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    
    # Image Information
    image_url = Column(String(500), nullable=False)
    
    # Cardiac Measurements (in millimeters)
    epss_mm = Column(Float, nullable=True)  # E-point septal separation
    tapse_mm = Column(Float, nullable=True)  # Tricuspid annular plane systolic excursion
    vd_vi_ratio = Column(Float, nullable=True)  # Right ventricle / Left ventricle ratio
    vi_diameter_mm = Column(Float, nullable=True)  # Left ventricle diameter
    
    # Model Prediction
    dvi_probability = Column(Float, nullable=True)  # Probability of left ventricular dysfunction
    
    # Scale Information
    scale_factor = Column(Float, nullable=False)  # Pixels to mm conversion factor
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    patient = relationship("Patient", back_populates="measurements")
    
    def __repr__(self) -> str:
        return f"<Measurement(id={self.id}, patient_id={self.patient_id}, epss={self.epss_mm})>"
    
    def to_dict(self) -> dict:
        """Convierte el modelo a diccionario."""
        return {
            "id": str(self.id),
            "patient_id": str(self.patient_id),
            "image_url": self.image_url,
            "epss_mm": self.epss_mm,
            "tapse_mm": self.tapse_mm,
            "vd_vi_ratio": self.vd_vi_ratio,
            "vi_diameter_mm": self.vi_diameter_mm,
            "dvi_probability": self.dvi_probability,
            "scale_factor": self.scale_factor,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
    
    @property
    def has_complete_measurements(self) -> bool:
        """Indica si todas las mediciones están completas."""
        return all([
            self.epss_mm is not None,
            self.tapse_mm is not None,
            self.vd_vi_ratio is not None,
            self.vi_diameter_mm is not None
        ])
