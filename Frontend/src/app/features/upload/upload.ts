import { Component, signal, computed, ViewEncapsulation } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { Card } from '../../shared/ui/card/card';
import { UploadService } from '../../core/services/upload.service';
import { ProcessService } from '../../core/services/process.service';
import { PredictionService } from '../../core/services/prediction.service';
import { 
  ProcessImageRequest, 
  ProcessImageResponse,
  MeasurementType 
} from '../../shared/models/measurement.model';
import { PredictResponse } from '../../shared/models/prediction.model';
import { PatientService } from '@core/services/patient.service';

@Component({
  selector: 'app-upload',
  standalone: true,
  imports: [CommonModule, FormsModule, Card],
  encapsulation: ViewEncapsulation.None,
  template: `
    <div class="upload-page">
      <div class="page-header">
        <h1>Nuevo Análisis</h1>
        <p class="subtitle">Sube una imagen POCUS para procesarla</p>
      </div>

      <div class="upload-grid">
        <!-- Sección de Upload -->
        <app-card class="upload-section">
          <h2>1. Seleccionar Imagen</h2>
          
          <div 
            class="drop-zone" 
            [class.has-file]="selectedFile()"
            [class.drag-over]="isDragOver()"
            (dragover)="onDragOver($event)"
            (dragleave)="onDragLeave($event)"
            (drop)="onDrop($event)"
            (click)="fileInput.click()"
          >
            <input 
              #fileInput 
              type="file" 
              accept="image/*" 
              hidden 
              (change)="onFileSelect($event)"
            />
            
            @if (!selectedFile()) {
              <div class="drop-zone-content">
                <img src="assets/images/upload-icon.svg" alt="Upload" class="upload-icon" />
                <p class="drop-text">Arrastra una imagen aquí</p>
                <p class="drop-subtext">o haz clic para seleccionar</p>
                <span class="file-types">JPEG, PNG</span>
              </div>
            } @else {
              <div class="file-preview">
                <img [src]="previewUrl()" alt="Preview" class="preview-image" />
                <div class="file-info">
                  <span class="file-name">{{ selectedFile()?.name }}</span>
                  <button class="remove-btn" (click)="removeFile($event)">Eliminar</button>
                </div>
              </div>
            }
          </div>
        </app-card>

        <!-- Sección de Configuración -->
        <app-card class="config-section">
          <h2>2. Configuración</h2>
          
          <div class="form-group">
            <label class="form-label">Tipo de Medición</label>
            <div class="toggle-group">
              <button 
                class="toggle-btn" 
                [class.active]="measurementType() === 'epss'"
                (click)="setMeasurementType('epss')"
              >
                EPSS
              </button>
              <button 
                class="toggle-btn" 
                [class.active]="measurementType() === 'tapse'"
                (click)="setMeasurementType('tapse')"
              >
                TAPSE
              </button>
            </div>
            <span class="form-help">
              @if (measurementType() === 'epss') {
                E-point Septal Separation - Separación septal punto E
              } @else {
                TAPSE - Excursión sistólica del plano annular tricúspideo
              }
            </span>
          </div>

          <div class="form-group">
            <label class="form-label">Escala (mm)</label>
            <input 
              type="number" 
              class="form-input"
              [(ngModel)]="scaleMm"
              min="1"
              max="100"
              step="0.1"
            />
            <span class="form-help">Milímetros representados en la escala visual de la imagen</span>
          </div>

          <div class="form-group">
            <label class="form-label">Escala en píxeles (opcional)</label>
            <input 
              type="number" 
              class="form-input"
              [(ngModel)]="scalePixels"
              min="1"
              placeholder="Detección automática"
            />
            <span class="form-help">Píxeles por mm. Si se deja vacío, se detecta automáticamente</span>
          </div>

          <div class="form-group">
            <label class="form-label">Paciente</label>
            <input 
              type="text" 
              class="form-input readonly"
              [value]="patientId"
              readonly
              placeholder="Sin paciente registrado"
            />
          </div>
        </app-card>

        <!-- Sección de Acción -->
        <app-card class="action-section">
          <h2>3. Procesar</h2>
          
          @if (error()) {
            <div class="error-message">
              {{ error() }}
            </div>
          }

          @if (isProcessing()) {
            <div class="processing-state">
              <div class="spinner"></div>
              <p>{{ processingMessage() }}</p>
            </div>
          } @else {
            <button 
              class="btn-primary full-width" 
              [disabled]="!canProcess()"
              (click)="processImage()"
            >
              Procesar Imagen
            </button>
          }

          <div class="steps-indicator">
            <div class="step" [class.active]="currentStep() >= 1" [class.done]="currentStep() > 1">
              <span class="step-number">1</span>
              <span class="step-label">Subir</span>
            </div>
            <div class="step-line" [class.active]="currentStep() > 1"></div>
            <div class="step" [class.active]="currentStep() >= 2" [class.done]="currentStep() > 2">
              <span class="step-number">2</span>
              <span class="step-label">Procesar</span>
            </div>
            <div class="step-line" [class.active]="currentStep() > 2"></div>
            <div class="step" [class.active]="currentStep() >= 3">
              <span class="step-number">3</span>
              <span class="step-label">Predicción</span>
            </div>
          </div>
        </app-card>
      </div>
    </div>
  `,
  styles: [`
    .upload-page {
      max-width: 1200px;
      margin: 0 auto;
    }

    .page-header {
      margin-bottom: var(--spacing-xl);
      
      h1 {
        font-size: var(--font-size-3xl);
        color: var(--primary-dark);
        margin-bottom: var(--spacing-xs);
      }
      
      .subtitle {
        color: var(--text-muted);
      }
    }

    .upload-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: var(--spacing-lg);

      app-card {
        h2 {
          font-size: var(--font-size-lg);
          margin-bottom: var(--spacing-lg);
          color: var(--primary-dark);
        }
      }
    }

    .upload-section {
      grid-row: span 2;
    }

    .drop-zone {
      border: 2px dashed var(--bg-secondary);
      border-radius: var(--border-radius-lg);
      padding: var(--spacing-2xl);
      text-align: center;
      cursor: pointer;
      transition: all var(--transition-fast);
      min-height: 300px;
      display: flex;
      align-items: center;
      justify-content: center;

      &:hover, &.drag-over {
        border-color: var(--primary-accent);
        background: var(--surface-hover);
      }

      &.has-file {
        border-style: solid;
        border-color: var(--primary-accent);
      }
    }

    .drop-zone-content {
      .upload-icon {
        width: 80px;
        height: 80px;
        margin-bottom: var(--spacing-md);
        opacity: 0.6;
      }

      .drop-text {
        font-size: var(--font-size-lg);
        color: var(--primary-dark);
        margin-bottom: var(--spacing-xs);
      }

      .drop-subtext {
        color: var(--text-muted);
        margin-bottom: var(--spacing-md);
      }

      .file-types {
        font-size: var(--font-size-sm);
        color: var(--text-muted);
        background: var(--bg-secondary);
        padding: var(--spacing-xs) var(--spacing-md);
        border-radius: var(--border-radius-sm);
      }
    }

    .file-preview {
      width: 100%;
      
      .preview-image {
        width: 100%;
        max-height: 250px;
        object-fit: contain;
        border-radius: var(--border-radius-md);
        margin-bottom: var(--spacing-md);
      }

      .file-info {
        display: flex;
        justify-content: space-between;
        align-items: center;

        .file-name {
          font-weight: 500;
          color: var(--primary-dark);
        }

        .remove-btn {
          background: none;
          border: none;
          color: var(--error);
          cursor: pointer;
          font-size: var(--font-size-sm);

          &:hover {
            text-decoration: underline;
          }
        }
      }
    }

    .form-group {
      margin-bottom: var(--spacing-lg);

      &:last-child {
        margin-bottom: 0;
      }
    }

    .form-label {
      display: block;
      font-weight: 600;
      color: var(--primary-dark);
      margin-bottom: var(--spacing-sm);
    }

    .form-input {
      width: 100%;
      padding: var(--spacing-md);
      border: 2px solid var(--bg-secondary);
      border-radius: var(--border-radius-md);
      font-size: var(--font-size-base);
      font-family: var(--font-family);
      transition: border-color var(--transition-fast);

      &:focus {
        outline: none;
        border-color: var(--primary-accent);
      }
    }

    .form-help {
      display: block;
      font-size: var(--font-size-sm);
      color: var(--text-muted);
      margin-top: var(--spacing-xs);
    }

    .toggle-group {
      display: flex;
      gap: var(--spacing-sm);
      margin-bottom: var(--spacing-sm);
    }

    .toggle-btn {
      flex: 1;
      padding: var(--spacing-md);
      border: 2px solid var(--bg-secondary);
      border-radius: var(--border-radius-md);
      background: var(--surface-light);
      color: var(--primary-dark);
      font-weight: 600;
      cursor: pointer;
      transition: all var(--transition-fast);

      &:hover {
        border-color: var(--primary-accent);
      }

      &.active {
        background: var(--primary-dark);
        border-color: var(--primary-dark);
        color: var(--text-light);
      }
    }

    .error-message {
      background: rgba(139, 64, 73, 0.1);
      border: 1px solid var(--error);
      color: var(--error);
      padding: var(--spacing-md);
      border-radius: var(--border-radius-md);
      margin-bottom: var(--spacing-lg);
    }

    .processing-state {
      text-align: center;
      padding: var(--spacing-xl);

      .spinner {
        width: 48px;
        height: 48px;
        border: 4px solid var(--bg-secondary);
        border-top-color: var(--primary-dark);
        border-radius: 50%;
        animation: spin 1s linear infinite;
        margin: 0 auto var(--spacing-md);
      }

      p {
        color: var(--text-muted);
      }
    }

    @keyframes spin {
      to { transform: rotate(360deg); }
    }

    .btn-primary {
      display: flex;
      align-items: center;
      justify-content: center;
      padding: var(--spacing-md) var(--spacing-lg);
      border-radius: var(--border-radius-md);
      font-size: var(--font-size-base);
      font-weight: 600;
      cursor: pointer;
      transition: all var(--transition-fast);
      border: none;
      background: var(--primary-dark);
      color: var(--text-light);

      &:hover:not(:disabled) {
        background: var(--primary-deep);
      }

      &:disabled {
        opacity: 0.5;
        cursor: not-allowed;
      }

      &.full-width {
        width: 100%;
      }
    }

    .steps-indicator {
      display: flex;
      align-items: center;
      justify-content: center;
      margin-top: var(--spacing-xl);
      padding-top: var(--spacing-lg);
      border-top: 1px solid var(--bg-secondary);
    }

    .step {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: var(--spacing-xs);

      .step-number {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        background: var(--bg-secondary);
        color: var(--text-muted);
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 600;
        font-size: var(--font-size-sm);
        transition: all var(--transition-fast);
      }

      .step-label {
        font-size: var(--font-size-xs);
        color: var(--text-muted);
      }

      &.active {
        .step-number {
          background: var(--primary-accent);
          color: var(--text-light);
        }
        .step-label {
          color: var(--primary-dark);
        }
      }

      &.done {
        .step-number {
          background: var(--success);
          color: var(--text-light);
        }
      }
    }

    .step-line {
      width: 40px;
      height: 2px;
      background: var(--bg-secondary);
      margin: 0 var(--spacing-sm);
      margin-bottom: 24px;
      transition: background var(--transition-fast);

      &.active {
        background: var(--success);
      }
    }

    @media (max-width: 768px) {
      .upload-grid {
        grid-template-columns: 1fr;
      }

      .upload-section {
        grid-row: span 1;
      }
    }
  `]
})
export class UploadView {
  // Signals para estado reactivo
  selectedFile = signal<File | null>(null);
  previewUrl = signal<string>('');
  measurementType = signal<MeasurementType>('epss');
  isDragOver = signal<boolean>(false);
  isProcessing = signal<boolean>(false);
  error = signal<string>('');
  currentStep = signal<number>(1);
  processingMessage = signal<string>('');

  // Datos del formulario
  scaleMm = 10.0;
  scalePixels: number | null = null;
  patientId = '';

  // Resultados del procesamiento
  processResult = signal<ProcessImageResponse | null>(null);
  predictionResult = signal<PredictResponse | null>(null);

  constructor(
    private uploadService: UploadService,
    private processService: ProcessService,
    private predictionService: PredictionService,
    private patientService: PatientService,  // 👈 agregar

    private router: Router
  ) {}
  ngOnInit(): void {
  const savedId = this.patientService.getPatientId();
  if (savedId) {
    this.patientId = savedId;  // se llena automáticamente
  } else {
    // Si no hay paciente registrado, volver al dashboard
    this.router.navigate(['/']);
  }
}

  canProcess = computed(() => this.selectedFile() !== null);

  setMeasurementType(type: MeasurementType): void {
    this.measurementType.set(type);
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver.set(true);
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver.set(false);
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver.set(false);

    const files = event.dataTransfer?.files;
    if (files && files.length > 0) {
      this.handleFile(files[0]);
    }
  }

  onFileSelect(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (input.files && input.files.length > 0) {
      this.handleFile(input.files[0]);
    }
  }

  handleFile(file: File): void {
    if (!file.type.startsWith('image/')) {
      this.error.set('Por favor selecciona un archivo de imagen válido');
      return;
    }

    this.selectedFile.set(file);
    this.error.set('');

    // Crear preview
    const reader = new FileReader();
    reader.onload = (e) => {
      this.previewUrl.set(e.target?.result as string);
    };
    reader.readAsDataURL(file);
  }

  removeFile(event: Event): void {
    event.stopPropagation();
    this.selectedFile.set(null);
    this.previewUrl.set('');
  }

processImage(): void {
  const file = this.selectedFile();
  if (!file) return;

  this.isProcessing.set(true);
  this.error.set('');
  this.currentStep.set(1);
  this.processingMessage.set('Subiendo imagen...');

  // Step 1: Upload
  this.uploadService.uploadImage(file, this.patientId || undefined).subscribe({
    next: (uploadResponse) => {
      this.currentStep.set(2);
      this.processingMessage.set('Procesando imagen...');

      // Step 2: Process
      const processRequest: ProcessImageRequest = {
        image_url: uploadResponse.image_url,
        tipo_medicion: this.measurementType(),
        scale_mm: this.scaleMm,
        scale_pixels_per_cm: this.scalePixels || undefined,
        patient_id: this.patientId || undefined
      };

      this.processService.processImage(processRequest).subscribe({
        next: (processResponse) => {
          this.processResult.set(processResponse);
          this.currentStep.set(3);
          this.processingMessage.set('Calculando predicción...');

          // Step 3: Predict — solo si tenemos patient_id
          // El backend busca las mediciones en BD automáticamente
          if (this.patientId) {
            this.predictionService.predictDVI(this.patientId).subscribe({
              next: (prediction) => {
                this.predictionResult.set(prediction);
                this.saveResults(processResponse, prediction);
                this.router.navigate(['/results']);
              },
              error: (err) => {
                console.error('Prediction error:', err);
                // Si falla la predicción, igual navegamos a results
                this.saveResults(processResponse, null);
                this.router.navigate(['/results']);
              }
            });
          } else {
            this.saveResults(processResponse, null);
            this.router.navigate(['/results']);
          }
        },
        error: (err) => {
          this.error.set(err.message || 'Error al procesar la imagen');
          this.isProcessing.set(false);
        }
      });
    },
    error: (err) => {
      this.error.set(err.message || 'Error al subir la imagen');
      this.isProcessing.set(false);
    }
  });
}

saveResults(process: ProcessImageResponse, prediction: PredictResponse | null): void {
  const results = {
    process,
    prediction,
    timestamp: new Date().toISOString()
  };
  localStorage.setItem('pocus_last_results', JSON.stringify(results));

  // Extraer datos para la vista de resultados
  const prob = prediction?.prediccion?.probabilidad_disfuncion_vi;

  localStorage.setItem('pocus_last_analysis', JSON.stringify({
    type: process.tipo_medicion,
    epss: process.epss_mm,
    tapse: process.tapse_mm,
    clasificacion: process.clasificacion_clinica?.clasificacion,
    fevi: process.clasificacion_clinica?.fevi_estimada ?? null,
    funcion_vd: process.clasificacion_clinica?.funcion_vd ?? null,
    resumen_clinico: prediction?.prediccion?.resumen_clinico ?? null,
    clasificacion_vi: prediction?.prediccion?.clasificacion_vi ?? null,
    clasificacion_vd: prediction?.prediccion?.clasificacion_vd ?? null,
    probability: prob != null ? Math.round(prob * 100) : null,
    patient_id: this.patientId || null
  }));
  }
}
