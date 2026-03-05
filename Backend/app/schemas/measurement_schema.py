"""
Schemas Pydantic para validación de datos de Mediciones.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, field_validator


class MeasurementBase(BaseModel):
    """
    Schema base para mediciones.
    """
    
    image_url: str = Field(..., description="URL de la imagen en Azure Blob")
    scale_factor: float = Field(..., gt=0, description="Factor de conversión píxeles a mm")


class MeasurementCreate(MeasurementBase):
    """
    Schema para crear una nueva medición.
    """
    
    patient_id: UUID = Field(..., description="ID del paciente")
    epss_mm: Optional[float] = Field(None, ge=0, description="EPSS en mm")
    tapse_mm: Optional[float] = Field(None, ge=0, description="TAPSE en mm")
    vd_vi_ratio: Optional[float] = Field(None, ge=0, description="Relación VD/VI")
    vi_diameter_mm: Optional[float] = Field(None, ge=0, description="Diámetro VI en mm")
    dvi_probability: Optional[float] = Field(None, ge=0, le=1, description="Probabilidad de DVI")


class MeasurementUpdate(BaseModel):
    """
    Schema para actualizar una medición.
    """
    
    epss_mm: Optional[float] = Field(None, ge=0)
    tapse_mm: Optional[float] = Field(None, ge=0)
    vd_vi_ratio: Optional[float] = Field(None, ge=0)
    vi_diameter_mm: Optional[float] = Field(None, ge=0)
    dvi_probability: Optional[float] = Field(None, ge=0, le=1)


class MeasurementResponse(MeasurementBase):
    """
    Schema para respuesta de medición.
    """
    
    id: UUID
    patient_id: UUID
    epss_mm: Optional[float] = None
    tapse_mm: Optional[float] = None
    vd_vi_ratio: Optional[float] = None
    vi_diameter_mm: Optional[float] = None
    dvi_probability: Optional[float] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}

class ClinicalClassification(BaseModel):
    """
    Clasificación clínica de una medición.
    """
    clasificacion: str
    descripcion: str
    severidad: int
    fevi_estimada: Optional[str] = None   # solo EPSS
    funcion_vd: Optional[str] = None      # solo TAPSE


class MeasurementsResponse(BaseModel):
    """
    Schema para respuesta de mediciones procesadas.
    """
    
    success: bool = Field(..., description="Indica si el procesamiento fue exitoso")
    measurements: Dict[str, Optional[float]] = Field(
        ..., 
        description="Diccionario con las mediciones extraídas"
    )
    image_url: str = Field(..., description="URL de la imagen procesada")
    
    @property
    def epss_mm(self) -> Optional[float]:
        return self.measurements.get("epss_mm")
    
    @property
    def tapse_mm(self) -> Optional[float]:
        return self.measurements.get("tapse_mm")
    
    @property
    def vd_vi_ratio(self) -> Optional[float]:
        return self.measurements.get("vd_vi_ratio")
    
    @property
    def vi_diameter_mm(self) -> Optional[float]:
        return self.measurements.get("vi_diameter_mm")


class ProcessImageRequest(BaseModel):
    """
    Schema para request de procesamiento de imagen.
    """
    image_url: str = Field(..., description="URL de la imagen en Azure Blob")
    tipo_medicion: str = Field(
        ...,
        description="Tipo de medición: 'epss' o 'tapse'",
        pattern="^(epss|tapse)$"
    )
    scale_mm: float = Field(10.0, gt=0, description="Milímetros por cm en la escala visual")
    scale_pixels_per_cm: Optional[float] = Field(
        None, gt=0,
        description="Píxeles por cm si se conoce. Si no se envía, se detecta automáticamente."
    )
    patient_id: Optional[UUID] = Field(None, description="ID del paciente (opcional)")



class ProcessImageResponse(BaseModel):
    """
    Schema para respuesta de procesamiento de imagen.
    """
    success: bool
    tipo_medicion: str
    image_url: str
    epss_mm: Optional[float] = None
    tapse_mm: Optional[float] = None
    metodo_deteccion: Optional[str] = None
    distancia_pixels: Optional[float] = None
    px_per_mm: Optional[float] = None
    clasificacion_clinica: Optional[ClinicalClassification] = None
    measurement_id: Optional[UUID] = None

class PredictRequest(BaseModel):
    """
    Schema para request de predicción.
    """
    
    patient_id: UUID = Field(..., description="ID del paciente")
    epss_mm: float = Field(..., ge=0, description="EPSS en mm")
    tapse_mm: float = Field(..., ge=0, description="TAPSE en mm")
    vd_vi_ratio: float = Field(..., ge=0, description="Relación VD/VI")
    vi_diameter_mm: Optional[float] = Field(None, ge=0, description="Diámetro VI en mm")


class PredictionResult(BaseModel):
    """
    Schema para resultado de predicción.
    """
    
    probability_dvi: float = Field(..., ge=0, le=1, description="Probabilidad de DVI")
    threshold: float = Field(..., description="Umbral de clasificación")
    classification: str = Field(..., description="Clasificación: high_risk o low_risk")



class PredictResponse(BaseModel):
    """
    Schema para respuesta de predicción.
    """
    
    success: bool
    prediction: PredictionResult


class GenerateReportRequest(BaseModel):
    """
    Schema para request de generación de reporte.
    """
    
    patient_id: UUID = Field(..., description="ID del paciente")
    template: str = Field("TEMPLATE_A", description="Plantilla de reporte a usar")


class ReportContent(BaseModel):
    """
    Schema para el contenido del reporte clínico.
    """
    
    datos_generales: str
    mediciones_derivadas: str
    interpretacion: str
    probabilidad_dvi: str
    estratificacion_riesgo: str
    recomendaciones: str
    nota_limitacion: str


class GenerateReportResponse(BaseModel):
    """
    Schema para respuesta de generación de reporte.
    """
    
    success: bool
    report: Dict[str, str]
    generated_at: datetime

class PredictFromPatientRequest(BaseModel):
    """
    Request para predicción buscando mediciones del paciente en BD.
    """
    patient_id: UUID = Field(..., description="ID del paciente")


class PredictionDetail(BaseModel):
    """
    Resultado detallado de predicción clínica.
    """
    probabilidad_disfuncion_vi: Optional[float] = None
    probabilidad_disfuncion_vd: Optional[float] = None
    clasificacion_vi: str
    clasificacion_vd: str
    fevi_estimada: Optional[str] = None
    resumen_clinico: str


class PredictDetailedResponse(BaseModel):
    """
    Respuesta completa de predicción.
    """
    success: bool
    patient_id: UUID
    epss_mm: Optional[float] = None
    tapse_mm: Optional[float] = None
    prediccion: PredictionDetail
    measurement_id: Optional[UUID] = None