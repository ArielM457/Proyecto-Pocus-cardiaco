import { Component, signal, OnInit, ViewEncapsulation } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { Card } from '../../shared/ui/card/card';
import { PredictionService } from '../../core/services/prediction.service';
import { ReportResponse } from '../../shared/models/prediction.model';
import { ChatService } from '../../core/services/chat.service';
import { ChatMessage } from '../../shared/models/prediction.model';
import { FormsModule } from '@angular/forms';

interface StoredResults {
  process: {
    tipo_medicion: string;
    epss_mm?: number | null;
    tapse_mm?: number | null;
    clasificacion_clinica: {
      clasificacion: string;
      descripcion: string;
      severidad: number;
      fevi_estimada?: string;
      funcion_vd?: string;
    } | null;
  };
  prediction: {
    prediccion: {
      probabilidad_disfuncion_vi: number | null;
      probabilidad_disfuncion_vd: number | null;
      clasificacion_vi: string;
      clasificacion_vd: string;
      fevi_estimada: string | null;
      resumen_clinico: string;
    };
  } | null;
  timestamp: string;
}

@Component({
  selector: 'app-report-view',
  standalone: true,
  imports: [CommonModule, Card,FormsModule],
  encapsulation: ViewEncapsulation.None,
  template: `
    <div class="report-page">
      <div class="page-header">
        <h1>Reporte Clínico</h1>
        <p class="subtitle">Análisis ecocardiográfico POCUS</p>
      </div>

      @if (!hasReportData()) {
        <!-- Estado vacío -->
        <div class="empty-state animate-fade-in">
          <app-card>
            <div class="empty-content">
              <img src="assets/images/report-icon.svg" alt="Reporte" />
              <h2>No hay datos disponibles</h2>
              <p>Primero debes realizar un análisis para generar el reporte.</p>
              <button class="btn-primary" (click)="goToUpload()">
                Nuevo Análisis
              </button>
            </div>
          </app-card>
        </div>
      } @else {
        <!-- Reporte -->
        <div class="report-container animate-slide-up">
          <!-- Encabezado -->
          <div class="report-header">
            <div class="logo-section">
              <div class="logo-icon">&#9829;</div>
              <div class="logo-text">
                <span class="system-name">POCUS</span>
                <span class="system-subtitle">Análisis Ecocardiográfico</span>
              </div>
            </div>
            <div class="report-meta">
              <span class="report-date">Fecha: {{ formatDate(results()?.timestamp) }}</span>
              <span class="report-id">ID: {{ generateReportId() }}</span>
            </div>
          </div>

          <!-- Contenido del Reporte -->
          <div class="report-content">
            <!-- Sección 1: Datos Generales -->
            <section class="report-section">
                <h2 class="section-title">6. Recomendaciones Clínicas</h2>
                <div class="section-content">
                    @if (reportContent()?.report?.['recomendaciones']) {
                    <p>{{ reportContent()!.report['recomendaciones'] }}</p>
                    } @else {
                    <ul class="recommendations-list">
                        <li>Considerar evaluación ecocardiográfica completa por cardiólogo.</li>
                        <li>Correlacionar hallazgos con clínica del paciente.</li>
                        <li>Seguimiento según hallazgos y condición clínica.</li>
                    </ul>
                    }
                </div>
                </section>

            <!-- Sección 2: Mediciones -->
            <section class="report-section">
              <h2 class="section-title">2. Mediciones Derivadas del POCUS</h2>
              <div class="section-content">
                <div class="measurements-grid">
                  @if (results()?.process?.tipo_medicion === 'epss') {
                    <div class="measurement-card">
                      <span class="measurement-label">EPSS</span>
                      <span class="measurement-value">{{ results()?.process?.epss_mm || '--' }} <small>mm</small></span>
                    </div>
                  } @else {
                    <div class="measurement-card">
                      <span class="measurement-label">TAPSE</span>
                      <span class="measurement-value">{{ results()?.process?.tapse_mm || '--' }} <small>mm</small></span>
                    </div>
                  }
                  
                  <div class="measurement-card">
                    <span class="measurement-label">Clasificación</span>
                    <span class="measurement-value classification">{{ results()?.process?.clasificacion_clinica?.clasificacion || '--' }}</span>
                  </div>
                </div>

                @if (results()?.process?.clasificacion_clinica?.fevi_estimada) {
                  <div class="extra-info">
                    <span class="extra-label">FEVI Estimada:</span>
                    <span class="extra-value">{{ results()?.process?.clasificacion_clinica?.fevi_estimada }}</span>
                  </div>
                }

                @if (results()?.process?.clasificacion_clinica?.funcion_vd) {
                  <div class="extra-info">
                    <span class="extra-label">Función del VD:</span>
                    <span class="extra-value">{{ results()?.process?.clasificacion_clinica?.funcion_vd }}</span>
                  </div>
                }
              </div>
            </section>

            <!-- Sección 3: Interpretación -->
            <section class="report-section">
              <h2 class="section-title">3. Interpretación de Mediciones</h2>
              <div class="section-content">
                <p class="interpretation-text">{{ results()?.process?.clasificacion_clinica?.descripcion || 'Sin datos disponibles.' }}</p>
              </div>
            </section>

            <!-- Sección 4: Probabilidad DVI -->
            <section class="report-section">
              <h2 class="section-title">4. Probabilidad Estimada de Disfunción Ventricular Izquierda</h2>
              <div class="section-content">
                <div class="probability-display">
                  <div class="probability-bar-container">
                    <div class="probability-bar">
                      <div class="probability-fill" [style.width.%]="probabilityPercent()"></div>
                    </div>
                    <div class="probability-labels">
                      <span>0%</span>
                      <span>{{ probabilityPercent() }}%</span>
                      <span>100%</span>
                    </div>
                  </div>
                  <div class="probability-classification" [class.high]="isHighRisk()">
                    {{ isHighRisk() ? 'Alto Riesgo' : 'Bajo Riesgo' }}
                  </div>
                </div>
              </div>
            </section>

            <!-- Sección 5: Estratificación -->
            <section class="report-section">
              <h2 class="section-title">5. Estratificación de Riesgo</h2>
              <div class="section-content">
                <div class="risk-info">
                  @if (isHighRisk()) {
                    <p>El paciente presenta <strong>alta probabilidad</strong> de disfunción ventricular izquierda basada en los parámetros ecocardiográficos medidos.</p>
                  } @else {
                    <p>El paciente presenta <strong>baja probabilidad</strong> de disfunción ventricular izquierda basada en los parámetros ecocardiográficos medidos.</p>
                  }
                </div>
              </div>
            </section>

            <!-- Sección 6: Recomendaciones -->
            <section class="report-section">
              <h2 class="section-title">6. Recomendaciones Clínicas</h2>
              <div class="section-content">
                <ul class="recommendations-list">
                  <li>Considerar evaluación ecocardiográfica completa por cardiólogo.</li>
                  <li>Correlacionar hallazgos con clínica del paciente.</li>
                  <li>Seguimiento según hallazgos y condición clínica.</li>
                </ul>
              </div>
            </section>

            <!-- Sección 7: Limitación -->
            <section class="report-section">
                <h2 class="section-title">7. Nota de Limitación</h2>
                    <div class="section-content">
                        <p class="limitation-text">
                        {{ reportContent()?.report?.['nota_limitacion'] || 'Este reporte es generado automáticamente mediante análisis de imagen POCUS y debe ser interpretado por un profesional de la salud cualificado.' }}
                        </p>
                    </div>
            </section>
          </div>

          <!-- Pie del Reporte -->
          <div class="report-footer">
            <p>Sistema de Análisis Ecocardiográfico POCUS - Powered by Vania Murillo De La Barra</p>
            <p>Este documento no constituye diagnóstico médico.</p>
          </div>
          <!-- Chat con IA -->
            <div class="chat-section">
              @if (!showChat()) {
                <div class="chat-trigger">
                  <button class="btn-chat-open" (click)="showChat.set(true)">
                    <span class="chat-icon">💬</span>
                    Consultar con IA Clínica
                  </button>
                  <p class="chat-hint">Realiza preguntas sobre EPSS, TAPSE o este análisis</p>
                </div>
              } @else {
                <div class="chat-container">
                  <div class="chat-header">
                    <span class="chat-title">💬 Asistente Clínico IA</span>
                    <button class="chat-close" (click)="showChat.set(false)">✕</button>
                  </div>

                  <div class="chat-messages" #chatMessages>
                    @if (chatHistory().length === 0) {
                      <div class="chat-welcome">
                        <p>Hola, soy tu asistente clínico especializado en ecocardiografía POCUS.</p>
                        <p>Puedes preguntarme sobre los valores de EPSS o TAPSE, su interpretación clínica o el análisis actual.</p>
                      </div>
                    }

                    @for (msg of chatHistory(); track $index) {
                      <div class="chat-message" [class.user]="msg.role === 'user'" [class.assistant]="msg.role === 'assistant'">
                        <span class="msg-role">{{ msg.role === 'user' ? 'Tú' : 'IA Clínica' }}</span>
                        <p class="msg-content">{{ msg.content }}</p>
                      </div>
                    }

                    @if (isChatLoading()) {
                      <div class="chat-message assistant">
                        <span class="msg-role">IA Clínica</span>
                        <div class="typing-indicator">
                          <span></span><span></span><span></span>
                        </div>
                      </div>
                    }

                    @if (chatError()) {
                      <div class="chat-error">{{ chatError() }}</div>
                    }
                  </div>

                  <div class="chat-input-area">
                    <input
                      type="text"
                      class="chat-input"
                      [(ngModel)]="chatInput"
                      placeholder="Escribe tu pregunta clínica..."
                      [disabled]="isChatLoading()"
                      (keydown.enter)="sendChatMessage()"
                    />
                    <button
                      class="chat-send"
                      [disabled]="!chatInput.trim() || isChatLoading()"
                      (click)="sendChatMessage()"
                    >
                      →
                    </button>
                  </div>
                </div>
              }
            </div>
        </div>

        <!-- Acciones -->
        <div class="actions-bar">
          <button class="btn-secondary" (click)="goToUpload()">
            Nuevo Análisis
          </button>
          <button class="btn-primary" (click)="downloadPdf()">
            Descargar PDF
          </button>
        </div>
      }
    </div>
  `,
  styles: [`
    .report-page {
      max-width: 900px;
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
          width: 120px;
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

    .report-container {
      background: var(--surface-light);
      border-radius: var(--border-radius-lg);
      box-shadow: var(--shadow-lg);
      overflow: hidden;
    }

    .report-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: var(--spacing-xl);
      background: var(--primary-dark);
      color: var(--text-light);
    }

    .logo-section {
      display: flex;
      align-items: center;
      gap: var(--spacing-md);

      .logo-icon {
        font-size: 2rem;
        color: var(--bg-secondary);
      }

      .logo-text {
        display: flex;
        flex-direction: column;

        .system-name {
          font-size: var(--font-size-xl);
          font-weight: 700;
          letter-spacing: 2px;
        }

        .system-subtitle {
          font-size: var(--font-size-sm);
          opacity: 0.7;
        }
      }
    }

    .report-meta {
      text-align: right;
      font-size: var(--font-size-sm);

      .report-id {
        display: block;
        opacity: 0.7;
      }
    }

    .report-content {
      padding: var(--spacing-xl);
    }

    .report-section {
      margin-bottom: var(--spacing-xl);
      page-break-inside: avoid;

      &:last-child {
        margin-bottom: 0;
      }
    }

    .section-title {
      font-size: var(--font-size-lg);
      font-weight: 600;
      color: var(--primary-dark);
      padding-bottom: var(--spacing-sm);
      border-bottom: 2px solid var(--primary-accent);
      margin-bottom: var(--spacing-md);
    }

    .section-content {
      color: var(--text-dark);
      line-height: 1.8;
    }

    .info-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: var(--spacing-md);
    }

    .info-item {
      display: flex;
      flex-direction: column;

      .info-label {
        font-size: var(--font-size-sm);
        color: var(--text-muted);
        margin-bottom: var(--spacing-xs);
      }

      .info-value {
        font-weight: 600;
        color: var(--primary-dark);
      }
    }

    .measurements-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: var(--spacing-md);
      margin-bottom: var(--spacing-md);
    }

    .measurement-card {
      background: var(--surface-card);
      padding: var(--spacing-lg);
      border-radius: var(--border-radius-md);
      text-align: center;

      .measurement-label {
        display: block;
        font-size: var(--font-size-sm);
        color: var(--text-muted);
        margin-bottom: var(--spacing-sm);
      }

      .measurement-value {
        font-size: var(--font-size-3xl);
        font-weight: 700;
        color: var(--primary-dark);

        small {
          font-size: var(--font-size-lg);
          font-weight: 400;
        }

        &.classification {
          font-size: var(--font-size-lg);
        }
      }
    }

    .extra-info {
      display: flex;
      gap: var(--spacing-sm);
      margin-top: var(--spacing-sm);

      .extra-label {
        font-weight: 600;
        color: var(--primary-dark);
      }

      .extra-value {
        color: var(--text-muted);
      }
    }

    .interpretation-text {
      color: var(--text-dark);
    }

    .probability-display {
      text-align: center;
    }

    .probability-bar-container {
      margin-bottom: var(--spacing-md);
    }

    .probability-bar {
      height: 24px;
      background: var(--bg-secondary);
      border-radius: 12px;
      overflow: hidden;
      margin-bottom: var(--spacing-xs);
    }

    .probability-fill {
      height: 100%;
      background: linear-gradient(90deg, var(--severity-0), var(--severity-1), var(--severity-2));
      border-radius: 12px;
      transition: width var(--transition-slow);
    }

    .probability-labels {
      display: flex;
      justify-content: space-between;
      font-size: var(--font-size-sm);
      color: var(--text-muted);
    }

    .probability-classification {
      display: inline-block;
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

    .risk-info {
      p {
        color: var(--text-dark);
        
        strong {
          color: var(--primary-dark);
        }
      }
    }

    .recommendations-list {
      padding-left: var(--spacing-lg);
      
      li {
        margin-bottom: var(--spacing-sm);
        color: var(--text-dark);
      }
    }

    .limitation-text {
      font-size: var(--font-size-sm);
      color: var(--text-muted);
      font-style: italic;
    }

    .report-footer {
      padding: var(--spacing-lg);
      background: var(--surface-card);
      text-align: center;
      border-top: 1px solid var(--bg-secondary);

      p {
        margin: 0;
        font-size: var(--font-size-sm);
        color: var(--text-muted);

        &:first-child {
          font-weight: 600;
          margin-bottom: var(--spacing-xs);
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
      margin-top: var(--spacing-xl);
      padding: var(--spacing-lg);
      background: var(--surface-light);
      border-radius: var(--border-radius-lg);
      box-shadow: var(--shadow-md);
    }

    @media (max-width: 768px) {
      .report-header {
        flex-direction: column;
        gap: var(--spacing-md);
        text-align: center;
      }

      .report-meta {
        text-align: center;
      }

      .info-grid, .measurements-grid {
        grid-template-columns: 1fr;
      }

      .actions-bar {
        flex-direction: column;
      }
    }
  `]
})
export class ReportView implements OnInit {
  results = signal<StoredResults | null>(null);
  hasReportData = signal<boolean>(false);
  reportContent = signal<ReportResponse | null>(null);
  chatHistory = signal<ChatMessage[]>([]);
  chatInput = '';
  isChatLoading = signal<boolean>(false);
  chatError = signal<string>('');
  showChat = signal<boolean>(false);
  constructor(
    private predictionService: PredictionService,
    private router: Router,
    private chatService: ChatService,

  ) {}

    ngOnInit(): void {
    const saved = localStorage.getItem('pocus_last_results');
    if (saved) {
        try {
        const data = JSON.parse(saved) as StoredResults;
        this.results.set(data);
        this.hasReportData.set(true);

        // Intentar cargar reporte guardado
        const reportSaved = localStorage.getItem('pocus_report');
        if (reportSaved) {
            this.reportContent.set(JSON.parse(reportSaved));
        } else {
            // Generar reporte automáticamente si hay patient_id
            const analysis = localStorage.getItem('pocus_last_analysis');
            if (analysis) {
            const parsed = JSON.parse(analysis);
            if (parsed.patient_id) {
                this.fetchReport(parsed.patient_id);
            }
            }
        }
        } catch {
        this.hasReportData.set(false);
        }
    }
    }


    fetchReport(patientId: string): void {
    this.predictionService.generateReport({
        patient_id: patientId,
        template: 'TEMPLATE_A'
    }).subscribe({
        next: (report) => {
        this.reportContent.set(report);
        localStorage.setItem('pocus_report', JSON.stringify(report));
        },
        error: (err) => console.error('Error generando reporte:', err)
    });
    }

    probabilityPercent(): number {
    const prob = this.results()?.prediction?.prediccion?.probabilidad_disfuncion_vi;
    return prob != null ? Math.round(prob * 100) : 0;
    }

    isHighRisk(): boolean {
    const clasificacion = this.results()?.prediction?.prediccion?.clasificacion_vi;
    return clasificacion !== 'NORMAL' && clasificacion !== undefined;
    }

  formatDate(timestamp: string | undefined): string {
    if (!timestamp) return '--';
    return new Date(timestamp).toLocaleDateString('es-ES', {
      day: '2-digit',
      month: 'long',
      year: 'numeric'
    });
  }

  generateReportId(): string {
    return 'POCUS-' + Math.random().toString(36).substring(2, 8).toUpperCase();
  }

  goToUpload(): void {
    this.router.navigate(['/upload']);
  }

  downloadPdf(): void {
    // Simulación de descarga PDF
    // En una implementación real, usaríamos jsPDF o html2canvas
    alert('Función de descarga PDF en desarrollo. Los resultados están disponibles en pantalla.');
  }
  sendChatMessage(): void {
  const message = this.chatInput.trim();
  if (!message || this.isChatLoading()) return;

  const analysis = JSON.parse(localStorage.getItem('pocus_last_analysis') || '{}');
  const tipo = analysis?.type || 'epss';

  // Agregar mensaje del usuario al historial local inmediatamente
  const userMsg: ChatMessage = { role: 'user', content: message };
  this.chatHistory.update(h => [...h, userMsg]);
  this.chatInput = '';
  this.isChatLoading.set(true);
  this.chatError.set('');

  this.chatService.sendMessage({
    message,
    history: this.chatHistory().slice(0, -1), // historial sin el mensaje que acabamos de agregar
    tipo_medicion: tipo
  }).subscribe({
    next: (response) => {
      this.chatHistory.set(response.history);
      this.isChatLoading.set(false);
    },
    error: (err) => {
      this.chatError.set('Error al conectar con la IA. Intenta nuevamente.');
      this.isChatLoading.set(false);
    }
  });
}
}
