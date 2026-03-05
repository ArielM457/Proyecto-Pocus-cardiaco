import { Component, Input, ViewEncapsulation } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-card',
  standalone: true,
  imports: [CommonModule],
  encapsulation: ViewEncapsulation.None,
  template: `
    <div class="card" [class.dark]="variant === 'dark'" [class.light]="variant === 'light'">
      @if (title) {
        <div class="card-header">
          <h3 class="card-title">{{ title }}</h3>
          @if (subtitle) {
            <p class="card-subtitle">{{ subtitle }}</p>
          }
        </div>
      }
      <div class="card-content">
        <ng-content></ng-content>
      </div>
    </div>
  `,
  styles: [`
    .card {
      background: var(--surface-light);
      border-radius: var(--border-radius-lg);
      box-shadow: var(--shadow-md);
      overflow: hidden;
      transition: transform var(--transition-fast), box-shadow var(--transition-fast);

      &:hover {
        transform: translateY(-2px);
        box-shadow: var(--shadow-lg);
      }

      &.dark {
        background: var(--primary-dark);
        color: var(--text-light);

        .card-title {
          color: var(--text-light);
        }

        .card-subtitle {
          color: var(--text-light);
          opacity: 0.7;
        }
      }

      &.light {
        background: var(--surface-card);
      }
    }

    .card-header {
      padding: var(--spacing-lg);
      border-bottom: 1px solid rgba(0,0,0,0.05);
    }

    .card-title {
      font-size: var(--font-size-lg);
      font-weight: 600;
      color: var(--primary-dark);
      margin: 0;
    }

    .card-subtitle {
      font-size: var(--font-size-sm);
      color: var(--text-muted);
      margin: var(--spacing-xs) 0 0;
    }

    .card-content {
      padding: var(--spacing-lg);
    }
  `]
})
export class Card {
  @Input() title?: string;
  @Input() subtitle?: string;
  @Input() variant: 'light' | 'dark' = 'light';
}
