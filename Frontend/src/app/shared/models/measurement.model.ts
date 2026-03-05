// ==========================================================================
// Measurement Models - Tipos para el procesamiento de imágenes POCUS
// ==========================================================================

export type MeasurementType = 'epss' | 'tapse';

export interface ClinicalClassification {
  clasificacion: string;
  descripcion: string;
  severidad: 0 | 1 | 2;
  fevi_estimada?: string;   // solo EPSS
  funcion_vd?: string;      // solo TAPSE
}

export interface ProcessImageResponse {
  success: boolean;
  tipo_medicion: MeasurementType;
  image_url: string;
  epss_mm: number | null;
  tapse_mm: number | null;
  metodo_deteccion: string | null;
  distancia_pixels: number | null;
  px_per_mm: number | null;
  clasificacion_clinica: ClinicalClassification | null;
  measurement_id: string | null;
}

export interface ProcessImageRequest {
  image_url: string;
  tipo_medicion: MeasurementType;
  scale_mm: number;
  scale_pixels_per_cm?: number;
  patient_id?: string;
}

export interface UploadResponse {
  success: boolean;
  image_url: string;
  filename: string;
  content_type: string;
}

// Para crear pacientes
export interface PatientCreateRequest {
  nombre: string;
  edad: number;
  sexo: string;
}

export interface PatientCreateResponse {
  success: boolean;
  patient_id: string;
}
export interface PatientCreateRequest {
  nombre: string;
  edad: number;
  sexo: string;
}

export interface PatientCreateResponse {
  success: boolean;
  patient_id: string;
  already_exists: boolean;
  message: string;
}