import { Component, signal, OnInit, ViewEncapsulation } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { Card } from '../../shared/ui/card/card';
import { ProcessImageResponse } from '../../shared/models/measurement.model';
import { PredictResponse } from '../../shared/models/prediction.model';

interface StoredResults {
  process: ProcessImageResponse;
  prediction: PredictResponse | null;
  timestamp: string;
}

@Component({
  selector: 'app-results',
  standalone: true,
  imports: [CommonModule, Card],
  encapsulation: ViewEncapsulation.None,
  template: `
    <div class="results-page">
      <div class="page-header">
        <h1>Resultados del Análisis</h1>
        <p class="subtitle">Métricas extraídas de la imagen POCUS</p>
      </div>

      @if (!hasResults()) {
        <!-- Estado vacío -->
        <div class="empty-state animate-fade-in">
          <app-card>
            <div class="empty-content">
              <img src="assets/images/empty-results.svg" alt="Sin resultados" />
              <h2>No hay análisis previo</h2>
              <p>Primero debes procesar una imagen para ver los resultados aquí.</p>
              <button class="btn-primary" (click)="goToUpload()">
                Nuevo Análisis
              </button>
            </div>
          </app-card>
        </div>
      } @else {
        <!-- Resultados -->
        <div class="results-grid animate-slide-up">
          <!-- Métrica Principal -->
          <app-card variant="dark" class="metric-main">
            <div class="metric-primary">
              <span class="metric-type">
                {{ results()?.process?.tipo_medicion === 'epss' ? 'EPSS' : 'TAPSE' }}
              </span>
              
              <div class="metric-value-large">
                @if (results()?.process?.tipo_medicion === 'epss') {
                  <span class="value">{{ results()?.process?.epss_mm || '--' }}</span>
                } @else {
                  <span class="value">{{ results()?.process?.tapse_mm || '--' }}</span>
                }
                <span class="unit">mm</span>
              </div>

              @if (results()?.process?.clasificacion_clinica) {
                <div class="classification-badge" [attr.data-severity]="results()?.process?.clasificacion_clinica?.severidad">
                  {{ results()?.process?.clasificacion_clinica?.clasificacion }}
                </div>
              }
            </div>
          </app-card>

          <!-- Detalles de la clasificación -->
          <app-card>
            <div class="detail-content">
              <h3>Clasificación Clínica</h3>
              
              @if (results()?.process?.clasificacion_clinica) {
                <p class="description">{{ results()?.process?.clasificacion_clinica?.descripcion }}</p>
                
                <div class="detail-grid">
                  <div class="detail-item">
                    <span class="detail-label">Severidad</span>
                    <span class="detail-value severity" [attr.data-severity]="results()?.process?.clasificacion_clinica?.severidad">
                      @switch (results()?.process?.clasificacion_clinica?.severidad) {
                        @case (0) { Normal }
                        @case (1) { Leve }
                        @case (2) { Moderada-Severa }
                      }
                    </span>
                  </div>

                  @if (results()?.process?.clasificacion_clinica?.fevi_estimada) {
                    <div class="detail-item">
                      <span class="detail-label">FEVI Estimada</span>
                      <span class="detail-value">{{ results()?.process?.clasificacion_clinica?.fevi_estimada }}</span>
                    </div>
                  }

                  @if (results()?.process?.clasificacion_clinica?.funcion_vd) {
                    <div class="detail-item">
                      <span class="detail-label">Función VD</span>
                      <span class="detail-value">{{ results()?.process?.clasificacion_clinica?.funcion_vd }}</span>
                    </div>
                  }
                </div>
              }
            </div>
          </app-card>

          <!-- Probabilidad DVI -->
          <app-card variant="dark" class="probability-card">
            <div class="probability-content">
              <h3>Probabilidad de Disfunción VI</h3>
              
              <div class="probability-visual">
                <svg viewBox="0 0 100 100" class="donut-chart">
                  <circle cx="50" cy="50" r="40" fill="none" stroke="rgba(255,255,255,0.2)" stroke-width="12" />
                  <circle 
                    cx="50" cy="50" r="40" 
                    fill="none" 
                    stroke="#DAF1DE" 
                    stroke-width="12"
                    stroke-linecap="round"
                    [attr.stroke-dasharray]="circumference"
                    [attr.stroke-dashoffset]="dashOffset()"
                    transform="rotate(-90 50 50)"
                  />
                </svg>
                <div class="probability-text">
                  <span class="percent">{{ probabilityPercent() }}%</span>
                  <span class="label">DVI</span>
                </div>
              </div>

              @if (results()?.prediction) {
                <div class="risk-badge" [class.high]="results()?.prediction?.prediccion?.clasificacion_vi !== 'NORMAL'">
                {{ results()?.prediction?.prediccion?.clasificacion_vi === 'NORMAL' ? 'Bajo Riesgo' : 'Alto Riesgo' }}
                </div>
                @if (results()?.prediction?.prediccion?.resumen_clinico) {
                <p class="resumen-clinico">
                    {{ results()?.prediction?.prediccion?.resumen_clinico }}
                </p>
                }
              }
            </div>
          </app-card>

          <!-- Información Técnica -->
          <app-card>
            <div class="tech-content">
              <h3>Información Técnica</h3>
              
              <div class="tech-grid">
                <div class="tech-item">
                  <span class="tech-label">Método de Detección</span>
                  <span class="tech-value">{{ results()?.process?.metodo_deteccion || 'Análisis automático' }}</span>
                </div>
                
                <div class="tech-item">
                  <span class="tech-label">Distancia (píxeles)</span>
                  <span class="tech-value">{{ results()?.process?.distancia_pixels?.toFixed(2) || '--' }} px</span>
                </div>
                
                <div class="tech-item">
                  <span class="tech-label">Escala</span>
                  <span class="tech-value">{{ results()?.process?.px_per_mm?.toFixed(2) || '--' }} px/mm</span>
                </div>

                <div class="tech-item">
                  <span class="tech-label">Fecha</span>
                  <span class="tech-value">{{ formatDate(results()?.timestamp) }}</span>
                </div>
              </div>
            </div>
          </app-card>
        </div>

        <!-- Acciones -->
        <div class="actions-bar">
          <button class="btn-secondary" (click)="goToUpload()">
            Nuevo Análisis
          </button>
          <button class="btn-primary" (click)="generateReport()">
            Generar Reporte
          </button>
        </div>
      }
    </div>
  `,
  styles: [`
    .results-page {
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

    .empty-state {
      display: flex;
      justify-content: center;
      padding: var(--spacing-2xl) 0;

      .empty-content {
        text-align: center;
        padding: var(--spacing-xl);

        img {
          width: 150px;
          height: auto;
          margin-bottom: var(--spacing-lg);
          opacity: 0.6;
        }

        h2 {
          color: var(--primary-dark);
          margin-bottom: var(--spacing-sm);
        }

        p {
          color: var(--text-muted);
          margin-bottom: var(--spacing-lg);
        }
      }
    }

    .results-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: var(--spacing-lg);
      margin-bottom: var(--spacing-xl);
    }

    .metric-main {
      grid-column: span 2;

      .metric-primary {
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: var(--spacing-xl);
        text-align: center;
      }

      .metric-type {
        font-size: var(--font-size-sm);
        text-transform: uppercase;
        letter-spacing: 2px;
        color: var(--text-light);
        opacity: 0.7;
        margin-bottom: var(--spacing-md);
      }

      .metric-value-large {
        display: flex;
        align-items: baseline;
        margin-bottom: var(--spacing-lg);

        .value {
          font-size: 5rem;
          font-weight: 700;
          color: var(--text-light);
          line-height: 1;
        }

        .unit {
          font-size: var(--font-size-2xl);
          color: var(--text-light);
          opacity: 0.7;
          margin-left: var(--spacing-sm);
        }
      }

      .classification-badge {
        padding: var(--spacing-sm) var(--spacing-lg);
        border-radius: var(--border-radius-lg);
        font-weight: 600;
        font-size: var(--font-size-base);
        
        &[data-severity="0"] {
          background: var(--severity-0);
          color: var(--severity-0-text);
        }
        
        &[data-severity="1"] {
          background: var(--severity-1);
          color: var(--severity-1-text);
        }
        
        &[data-severity="2"] {
          background: var(--severity-2);
          color: var(--severity-2-text);
        }
      }
    }

    .detail-content, .tech-content {
      padding: var(--spacing-md);

      h3 {
        font-size: var(--font-size-lg);
        color: var(--primary-dark);
        margin-bottom: var(--spacing-lg);
      }
    }

    .description {
      color: var(--text-muted);
      line-height: 1.6;
      margin-bottom: var(--spacing-lg);
    }

    .detail-grid, .tech-grid {
      display: grid;
      gap: var(--spacing-md);
    }

    .detail-item, .tech-item {
      display: flex;
      justify-content: space-between;
      padding: var(--spacing-sm) 0;
      border-bottom: 1px solid var(--bg-secondary);

      &:last-child {
        border-bottom: none;
      }
    }

    .detail-label, .tech-label {
      color: var(--text-muted);
      font-size: var(--font-size-sm);
    }

    .detail-value, .tech-value {
      font-weight: 600;
      color: var(--primary-dark);

      &.severity {
        padding: var(--spacing-xs) var(--spacing-sm);
        border-radius: var(--border-radius-sm);
        font-size: var(--font-size-sm);
        
        &[data-severity="0"] {
          background: var(--severity-0);
          color: var(--severity-0-text);
        }
        
        &[data-severity="1"] {
          background: var(--severity-1);
          color: var(--severity-1-text);
        }
        
        &[data-severity="2"] {
          background: var(--severity-2);
          color: var(--severity-2-text);
        }
      }
    }

    .probability-card {
      .probability-content {
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: var(--spacing-lg);
        text-align: center;

        h3 {
          color: var(--text-light);
          margin-bottom: var(--spacing-lg);
        }
      }

      .probability-visual {
        position: relative;
        width: 160px;
        height: 160px;
        margin-bottom: var(--spacing-lg);

        .donut-chart {
          width: 100%;
          height: 100%;
        }

        .probability-text {
          position: absolute;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%);
          text-align: center;

          .percent {
            display: block;
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--text-light);
            line-height: 1;
          }

          .label {
            font-size: var(--font-size-sm);
            color: var(--text-light);
            opacity: 0.7;
          }
        }
      }

      .risk-badge {
        padding: var(--spacing-sm) var(--spacing-lg);
        border-radius: var(--border-radius-lg);
        font-weight: 600;
        background: var(--risk-low-bg);
        color: var(--risk-low-text);

        &.high {
          background: var(--risk-high-bg);
          color: var(--risk-high-text);
        }
      }
    }

    .btn-primary, .btn-secondary {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: var(--spacing-md) var(--spacing-xl);
      border-radius: var(--border-radius-md);
      font-size: var(--font-size-base);
      font-weight: 600;
      cursor: pointer;
      transition: all var(--transition-fast);
      border: none;
    }

    .btn-primary {
      background: var(--primary-dark);
      color: var(--text-light);

      &:hover {
        background: var(--primary-deep);
      }
    }

    .btn-secondary {
      background: var(--surface-light);
      color: var(--primary-dark);
      border: 2px solid var(--primary-medium);

      &:hover {
        background: var(--surface-hover);
      }
    }

    .actions-bar {
      display: flex;
      justify-content: center;
      gap: var(--spacing-md);
      padding: var(--spacing-lg);
      background: var(--surface-light);
      border-radius: var(--border-radius-lg);
      box-shadow: var(--shadow-md);
    }

    @media (max-width: 768px) {
      .results-grid {
        grid-template-columns: 1fr;
      }

      .metric-main {
        grid-column: span 1;
      }

      .actions-bar {
        flex-direction: column;
      }
    }
  `]
})
export class ResultsView implements OnInit {
  results = signal<StoredResults | null>(null);
  hasResults = signal<boolean>(false);
  
  circumference = 2 * Math.PI * 40; // 2πr where r=40

  constructor(private router: Router) {}

  ngOnInit(): void {
    const saved = localStorage.getItem('pocus_last_results');
    if (saved) {
      try {
        const data = JSON.parse(saved) as StoredResults;
        this.results.set(data);
        this.hasResults.set(true);
      } catch {
        this.hasResults.set(false);
      }
    }
  }

  dashOffset(): number {
    const percent = this.probabilityPercent();
    return this.circumference - (percent / 100) * this.circumference;
  }

    probabilityPercent(): number {
    const prob = this.results()?.prediction?.prediccion?.probabilidad_disfuncion_vi;
    if (prob != null) {
        return Math.round(prob * 100);
    }
    return 0;
    }

  formatDate(timestamp: string | undefined): string {
    if (!timestamp) return '--';
    return new Date(timestamp).toLocaleDateString('es-ES', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  goToUpload(): void {
    this.router.navigate(['/upload']);
  }

  generateReport(): void {
    this.router.navigate(['/report']);
  }
}
