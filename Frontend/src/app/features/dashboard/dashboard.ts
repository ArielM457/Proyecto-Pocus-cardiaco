import { Component, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { Card } from '../../shared/ui/card/card';
import { PatientService } from '../../core/services/patient.service';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, Card],
  template: `
    <div class="dashboard">
      <div class="dashboard-header">
        <h1>Panel de Control</h1>
        <p class="subtitle">Sistema de Análisis Ecocardiográfico POCUS</p>
      </div>

      @if (!patientReady()) {
        <!-- Formulario de registro de paciente -->
        <div class="welcome-section animate-fade-in">
          <app-card class="patient-form-card">
            <div class="form-header">
              <div class="form-icon">&#9829;</div>
              <h2>Datos del Paciente</h2>
              <p>Ingresa los datos del paciente para comenzar el análisis</p>
            </div>

            @if (formError()) {
              <div class="error-message">{{ formError() }}</div>
            }

            <div class="form-body">
              <div class="form-group">
                <label class="form-label">Nombre completo</label>
                <input
                  type="text"
                  class="form-input"
                  [(ngModel)]="nombre"
                  placeholder="Ej: Juan Pérez García"
                  [disabled]="isSubmitting()"
                />
              </div>

              <div class="form-row">
                <div class="form-group">
                  <label class="form-label">Edad</label>
                  <input
                    type="number"
                    class="form-input"
                    [(ngModel)]="edad"
                    min="1"
                    max="120"
                    placeholder="Ej: 65"
                    [disabled]="isSubmitting()"
                  />
                </div>

                <div class="form-group">
                  <label class="form-label">Sexo</label>
                  <select
                    class="form-input"
                    [(ngModel)]="sexo"
                    [disabled]="isSubmitting()"
                  >
                    <option value="">Seleccionar</option>
                    <option value="Masculino">Masculino</option>
                    <option value="Femenino">Femenino</option>
                    <option value="Otro">Otro</option>
                  </select>
                </div>
              </div>

              @if (isSubmitting()) {
                <div class="submitting-state">
                  <div class="spinner"></div>
                  <span>Verificando paciente...</span>
                </div>
              } @else {
                <button
                  class="btn-primary full-width"
                  [disabled]="!canSubmit()"
                  (click)="registerPatient()"
                >
                  Continuar al Análisis →
                </button>
              }
            </div>
          </app-card>
        </div>

      } @else {
        <!-- Dashboard con paciente registrado -->
        <div class="dashboard-grid animate-slide-up">

          <!-- Card de bienvenida del paciente -->
          <app-card class="patient-card">
            <div class="patient-info">
              <div class="patient-avatar">{{ patientInitial() }}</div>
              <div class="patient-details">
                <h3>{{ nombre }}</h3>
                <span class="patient-meta">{{ edad }} años · {{ sexo }}</span>
                @if (patientAlreadyExisted()) {
                  <span class="patient-badge existing">Paciente existente</span>
                } @else {
                  <span class="patient-badge new">Nuevo paciente</span>
                }
              </div>
            </div>
          </app-card>

          <!-- Card de probabilidad DVI si hay análisis previo -->
          @if (hasAnalysis()) {
            <app-card variant="dark" class="probability-card">
              <div class="probability-content">
                <span class="probability-label">Último Análisis - Probabilidad DVI</span>
                <div class="probability-value">
                  <span class="value">{{ lastAnalysis()?.probability ?? 0 }}</span>
                  <span class="percent">%</span>
                </div>
                <div class="probability-bar">
                  <div class="bar-fill" [style.width.%]="lastAnalysis()?.probability ?? 0"></div>
                </div>
                <span class="classification" [class.high-risk]="isHighRisk()">
                  {{ isHighRisk() ? 'Alto Riesgo' : 'Bajo Riesgo' }}
                </span>
              </div>
            </app-card>

            <app-card>
              <div class="metric-content">
                <h3>Última Medición</h3>
                @if (lastAnalysis()?.type === 'epss') {
                  <div class="metric">
                    <span class="metric-label">EPSS</span>
                    <span class="metric-value">{{ lastAnalysis()?.epss || '--' }} <small>mm</small></span>
                  </div>
                  @if (lastAnalysis()?.fevi) {
                    <span class="metric-subtitle">FEVI estimada: {{ lastAnalysis()?.fevi }}</span>
                  }
                } @else {
                  <div class="metric">
                    <span class="metric-label">TAPSE</span>
                    <span class="metric-value">{{ lastAnalysis()?.tapse || '--' }} <small>mm</small></span>
                  </div>
                  @if (lastAnalysis()?.funcion_vd) {
                    <span class="metric-subtitle">Función VD: {{ lastAnalysis()?.funcion_vd }}</span>
                  }
                }
              </div>
            </app-card>
          }

          <!-- Acciones -->
          <app-card>
            <div class="action-content">
              <h3>Acciones</h3>
              <button class="btn-primary full-width" (click)="startNewAnalysis()">
                Nuevo Análisis
              </button>
              @if (hasReport()) {
                <button class="btn-secondary full-width" (click)="viewReport()">
                  Ver Reporte
                </button>
              }
              <button class="btn-ghost full-width" (click)="changePatient()">
                Cambiar Paciente
              </button>
            </div>
          </app-card>

        </div>
      }
    </div>
  `,
  styles: [`
    .dashboard { max-width: 1200px; margin: 0 auto; }

    .dashboard-header {
      margin-bottom: var(--spacing-xl);
      h1 { font-size: var(--font-size-3xl); color: var(--primary-dark); margin-bottom: var(--spacing-xs); }
      .subtitle { color: var(--text-muted); font-size: var(--font-size-lg); }
    }

    .welcome-section {
      display: flex;
      justify-content: center;
      padding: var(--spacing-2xl) 0;
    }

    .patient-form-card {
      width: 100%;
      max-width: 480px;
    }

    .form-header {
      text-align: center;
      margin-bottom: var(--spacing-xl);

      .form-icon {
        font-size: 2.5rem;
        color: var(--primary-accent);
        margin-bottom: var(--spacing-md);
      }

      h2 { color: var(--primary-dark); margin-bottom: var(--spacing-sm); }
      p { color: var(--text-muted); font-size: var(--font-size-sm); }
    }

    .form-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: var(--spacing-md);
    }

    .form-group {
      margin-bottom: var(--spacing-lg);
    }

    .form-label {
      display: block;
      font-weight: 600;
      color: var(--primary-dark);
      margin-bottom: var(--spacing-sm);
      font-size: var(--font-size-sm);
    }

    .form-input {
      width: 100%;
      padding: var(--spacing-md);
      border: 2px solid var(--bg-secondary);
      border-radius: var(--border-radius-md);
      font-size: var(--font-size-base);
      font-family: var(--font-family);
      background: var(--surface-light);
      transition: border-color var(--transition-fast);

      &:focus { outline: none; border-color: var(--primary-accent); }
      &:disabled { opacity: 0.6; cursor: not-allowed; }
    }

    .error-message {
      background: rgba(161,69,79,0.1);
      border: 1px solid var(--error);
      color: var(--error);
      padding: var(--spacing-md);
      border-radius: var(--border-radius-md);
      margin-bottom: var(--spacing-lg);
      font-size: var(--font-size-sm);
    }

    .submitting-state {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: var(--spacing-md);
      padding: var(--spacing-md);
      color: var(--text-muted);

      .spinner {
        width: 20px;
        height: 20px;
        border: 3px solid var(--bg-secondary);
        border-top-color: var(--primary-dark);
        border-radius: 50%;
        animation: spin 1s linear infinite;
      }
    }

    @keyframes spin { to { transform: rotate(360deg); } }

    .dashboard-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: var(--spacing-lg);
    }

    .patient-card {
      grid-column: span 3;

      .patient-info {
        display: flex;
        align-items: center;
        gap: var(--spacing-lg);
      }

      .patient-avatar {
        width: 56px;
        height: 56px;
        border-radius: 50%;
        background: var(--primary-dark);
        color: var(--text-light);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: var(--font-size-2xl);
        font-weight: 700;
        flex-shrink: 0;
      }

      .patient-details {
        display: flex;
        flex-direction: column;
        gap: var(--spacing-xs);

        h3 { color: var(--primary-dark); margin: 0; }

        .patient-meta {
          font-size: var(--font-size-sm);
          color: var(--text-muted);
        }

        .patient-badge {
          display: inline-block;
          padding: 2px var(--spacing-sm);
          border-radius: var(--border-radius-sm);
          font-size: var(--font-size-xs);
          font-weight: 600;

          &.existing { background: var(--bg-secondary); color: var(--primary-dark); }
          &.new { background: var(--primary-accent); color: var(--text-light); }
        }
      }
    }

    .probability-card {
      grid-column: span 2;

      .probability-content {
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: var(--spacing-lg);
      }

      .probability-label {
        font-size: var(--font-size-sm);
        color: var(--text-light);
        opacity: 0.8;
        margin-bottom: var(--spacing-md);
      }

      .probability-value {
        display: flex;
        align-items: baseline;
        margin-bottom: var(--spacing-lg);

        .value { font-size: 4rem; font-weight: 700; color: var(--text-light); line-height: 1; }
        .percent { font-size: var(--font-size-2xl); color: var(--text-light); opacity: 0.8; }
      }

      .probability-bar {
        width: 100%;
        height: 8px;
        background: rgba(255,255,255,0.2);
        border-radius: 4px;
        margin-bottom: var(--spacing-md);
        overflow: hidden;

        .bar-fill {
          height: 100%;
          background: var(--color-mint-pale);
          border-radius: 4px;
          transition: width var(--transition-slow);
        }
      }

      .classification {
        padding: var(--spacing-xs) var(--spacing-md);
        border-radius: var(--border-radius-lg);
        font-size: var(--font-size-sm);
        font-weight: 600;
        background: var(--risk-low-bg);
        color: var(--risk-low-text);

        &.high-risk { background: var(--risk-high-bg); color: var(--risk-high-text); }
      }
    }

    .metric-content, .action-content {
      padding: var(--spacing-md);
      h3 { font-size: var(--font-size-lg); margin-bottom: var(--spacing-lg); color: var(--primary-dark); }
    }

    .metric {
      display: flex;
      flex-direction: column;
      margin-bottom: var(--spacing-md);

      .metric-label { font-size: var(--font-size-sm); color: var(--text-muted); margin-bottom: var(--spacing-xs); }
      .metric-value { font-size: var(--font-size-3xl); font-weight: 700; color: var(--primary-dark); small { font-size: var(--font-size-lg); font-weight: 400; opacity: 0.7; } }
    }

    .metric-subtitle { font-size: var(--font-size-sm); color: var(--text-muted); }

    .btn-primary, .btn-secondary, .btn-ghost {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: var(--spacing-md) var(--spacing-lg);
      border-radius: var(--border-radius-md);
      font-size: var(--font-size-base);
      font-weight: 600;
      cursor: pointer;
      transition: all var(--transition-fast);
      border: none;
      width: 100%;
      margin-bottom: var(--spacing-sm);

      &:disabled { opacity: 0.5; cursor: not-allowed; }
      &:last-child { margin-bottom: 0; }
    }

    .btn-primary { background: var(--primary-dark); color: var(--text-light); &:hover:not(:disabled) { background: var(--primary-deep); } }
    .btn-secondary { background: var(--surface-light); color: var(--primary-dark); border: 2px solid var(--primary-medium); &:hover { background: var(--surface-hover); } }
    .btn-ghost { background: transparent; color: var(--text-muted); border: 1px solid var(--bg-secondary); &:hover { background: var(--surface-hover); } }

    @media (max-width: 1024px) {
      .dashboard-grid { grid-template-columns: 1fr; }
      .patient-card, .probability-card { grid-column: span 1; }
    }
  `]
})
export class DashboardView implements OnInit {
  // Estado del formulario
  nombre = '';
  edad: number | null = null;
  sexo = '';
  isSubmitting = signal<boolean>(false);
  formError = signal<string>('');
  patientReady = signal<boolean>(false);
  patientAlreadyExisted = signal<boolean>(false);

  // Estado del análisis
  hasAnalysis = signal<boolean>(false);
  hasReport = signal<boolean>(false);
  lastAnalysis = signal<any | null>(null);

  constructor(
    private patientService: PatientService,
    private router: Router
  ) {}

  ngOnInit(): void {
    // Si ya hay un patient_id guardado, saltar el formulario
    const savedId = this.patientService.getPatientId();
    if (savedId) {
      this.patientReady.set(true);

      // Recuperar nombre/edad/sexo si están guardados
      const savedPatient = localStorage.getItem('pocus_patient_info');
      if (savedPatient) {
        const info = JSON.parse(savedPatient);
        this.nombre = info.nombre;
        this.edad = info.edad;
        this.sexo = info.sexo;
        this.patientAlreadyExisted.set(info.already_existed ?? false);
      }
    }

    // Cargar último análisis si existe
    const saved = localStorage.getItem('pocus_last_analysis');
    if (saved) {
      try {
        this.lastAnalysis.set(JSON.parse(saved));
        this.hasAnalysis.set(true);
        this.hasReport.set(!!localStorage.getItem('pocus_report'));
      } catch { /* ignorar */ }
    }
  }

  canSubmit(): boolean {
    return !!(this.nombre.trim() && this.edad && this.edad > 0 && this.sexo);
  }

  registerPatient(): void {
    if (!this.canSubmit()) return;

    this.isSubmitting.set(true);
    this.formError.set('');

    this.patientService.registerOrFind({
      nombre: this.nombre.trim(),
      edad: this.edad!,
      sexo: this.sexo
    }).subscribe({
      next: (response) => {
        // Guardar patient_id e info del paciente
        this.patientService.savePatientId(response.patient_id);
        localStorage.setItem('pocus_patient_info', JSON.stringify({
          nombre: this.nombre.trim(),
          edad: this.edad,
          sexo: this.sexo,
          already_existed: response.already_exists
        }));

        this.patientAlreadyExisted.set(response.already_exists);
        this.patientReady.set(true);
        this.isSubmitting.set(false);

        // Ir directo al análisis
        this.router.navigate(['/upload']);
      },
      error: (err) => {
        this.formError.set(err.message || 'Error al registrar paciente');
        this.isSubmitting.set(false);
      }
    });
  }

  patientInitial(): string {
    return this.nombre ? this.nombre.charAt(0).toUpperCase() : '?';
  }

  isHighRisk(): boolean {
    const analysis = this.lastAnalysis();
    if (!analysis) return false;
    if (analysis.clasificacion_vi) return analysis.clasificacion_vi !== 'NORMAL';
    return (analysis.probability ?? 0) >= 50;
  }

  startNewAnalysis(): void {
    this.router.navigate(['/upload']);
  }

  viewReport(): void {
    this.router.navigate(['/report']);
  }

  changePatient(): void {
    // Limpiar todo y volver al formulario
    this.patientService.clearPatientId();
    localStorage.removeItem('pocus_patient_info');
    localStorage.removeItem('pocus_last_analysis');
    localStorage.removeItem('pocus_last_results');
    localStorage.removeItem('pocus_report');
    this.patientReady.set(false);
    this.hasAnalysis.set(false);
    this.nombre = '';
    this.edad = null;
    this.sexo = '';
  }
}