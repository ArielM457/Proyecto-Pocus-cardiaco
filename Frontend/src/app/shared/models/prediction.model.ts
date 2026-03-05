// ==========================================================================
// Prediction Models - Alineados con backend actualizado
// ==========================================================================

export interface PredictionDetail {
  probabilidad_disfuncion_vi: number | null;
  probabilidad_disfuncion_vd: number | null;
  clasificacion_vi: 'NORMAL' | 'DISFUNCION_LEVE' | 'DISFUNCION_MODERADA_SEVERA' | 'NO_EVALUADO';
  clasificacion_vd: 'NORMAL' | 'DISFUNCION_LEVE_MODERADA' | 'DISFUNCION_SEVERA' | 'NO_EVALUADO';
  fevi_estimada: string | null;
  resumen_clinico: string;
}

export interface PredictResponse {
  success: boolean;
  patient_id: string;
  epss_mm: number | null;
  tapse_mm: number | null;
  prediccion: PredictionDetail;
  measurement_id: string | null;
}

// El request ahora solo necesita patient_id — el backend busca las mediciones en BD
export interface PredictRequest {
  patient_id: string;
}

export interface ReportResponse {
  success: boolean;
  report: Record<string, string>;
  generated_at: string;
}

export interface ReportRequest {
  patient_id: string;
  template: 'TEMPLATE_A';
}

export interface SimpleReportRequest {
  patient_id: string;
  epss_mm?: number;
  tapse_mm?: number;
  vd_vi_ratio?: number;
  vi_diameter_mm?: number;
  edad?: number;
  sexo?: string;
  template: 'TEMPLATE_A';
}
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface ChatRequest {
  message: string;
  history: ChatMessage[];
  tipo_medicion: 'epss' | 'tapse';
}

export interface ChatResponse {
  success: boolean;
  reply: string;
  history: ChatMessage[];
}