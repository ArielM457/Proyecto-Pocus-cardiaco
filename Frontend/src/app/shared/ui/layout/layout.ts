import { Component, signal, ViewEncapsulation } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';

@Component({
  selector: 'app-layout',
  standalone: true,
  imports: [CommonModule, RouterModule],
  encapsulation: ViewEncapsulation.None,
  template: `
    <div class="layout" [class.sidebar-collapsed]="sidebarCollapsed()">
      <!-- Header -->
      <header class="header">
        <div class="header-left">
          <button class="menu-toggle" (click)="toggleSidebar()">
            <span class="menu-icon"></span>
          </button>
          <div class="logo">
            <span class="logo-icon">♥</span>
            <span class="logo-text">POCUS</span>
          </div>
        </div>
        <div class="header-right">
          <span class="version">v1.0.0</span>
        </div>
      </header>

      <!-- Sidebar -->
      <aside class="sidebar">
        <nav class="nav-menu">
          <a routerLink="/dashboard" routerLinkActive="active" class="nav-item">
            <span class="nav-icon">▫</span>
            <span class="nav-label">Dashboard</span>
          </a>
          <a routerLink="/upload" routerLinkActive="active" class="nav-item">
            <span class="nav-icon">↑</span>
            <span class="nav-label">Nuevo Análisis</span>
          </a>
          <a routerLink="/results" routerLinkActive="active" class="nav-item">
            <span class="nav-icon">▢</span>
            <span class="nav-label">Resultados</span>
          </a>
          <a routerLink="/report" routerLinkActive="active" class="nav-item">
            <span class="nav-icon">≡</span>
            <span class="nav-label">Reportes</span>
          </a>
        </nav>
      </aside>

      <!-- Main Content -->
      <main class="main-content">
        <ng-content></ng-content>
      </main>
    </div>
  `,
  styles: [`
    .layout {
      display: grid;
      grid-template-areas:
        "header header"
        "sidebar main";
      grid-template-columns: 260px 1fr;
      grid-template-rows: 64px 1fr;
      min-height: 100vh;
      background: var(--bg-primary);
    }

    .layout.sidebar-collapsed {
      grid-template-columns: 72px 1fr;
    }

    .layout.sidebar-collapsed .sidebar .nav-label {
      opacity: 0;
      width: 0;
    }

    .header {
      grid-area: header;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 var(--spacing-lg);
      background: var(--primary-dark);
      color: var(--text-light);
      position: sticky;
      top: 0;
      z-index: 100;
    }

    .header-left {
      display: flex;
      align-items: center;
      gap: var(--spacing-md);
    }

    .menu-toggle {
      background: transparent;
      border: none;
      cursor: pointer;
      padding: var(--spacing-sm);
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .menu-icon {
      display: block;
      width: 24px;
      height: 2px;
      background: var(--text-light);
      position: relative;
    }

    .menu-icon::before,
    .menu-icon::after {
      content: '';
      position: absolute;
      width: 100%;
      height: 2px;
      background: var(--text-light);
      left: 0;
    }

    .menu-icon::before { top: -8px; }
    .menu-icon::after { top: 8px; }

    .logo {
      display: flex;
      align-items: center;
      gap: var(--spacing-sm);
    }

    .logo-icon {
      font-size: 24px;
      color: var(--color-mint-pale);
    }

    .logo-text {
      font-size: var(--font-size-xl);
      font-weight: 700;
      letter-spacing: 2px;
      color: var(--text-light);
    }

    .header-right .version {
      font-size: var(--font-size-sm);
      opacity: 0.7;
      color: var(--text-light);
    }

    .sidebar {
      grid-area: sidebar;
      background: var(--primary-medium);
      padding: var(--spacing-lg) 0;
      overflow: hidden;
    }

    .nav-menu {
      display: flex;
      flex-direction: column;
      gap: var(--spacing-xs);
      padding: 0 var(--spacing-sm);
    }

    .nav-item {
      display: flex;
      align-items: center;
      gap: var(--spacing-md);
      padding: var(--spacing-md) var(--spacing-md);
      color: var(--text-light);
      text-decoration: none;
      border-radius: var(--border-radius-md);
      transition: all var(--transition-fast);
      opacity: 0.8;
    }

    .nav-item:hover {
      background: rgba(255,255,255,0.1);
      opacity: 1;
    }

    .nav-item.active {
      background: var(--primary-accent);
      opacity: 1;
    }

    .nav-icon {
      font-size: 18px;
      width: 24px;
      text-align: center;
    }

    .nav-label {
      font-size: var(--font-size-sm);
      font-weight: 500;
      white-space: nowrap;
      transition: opacity var(--transition-fast);
    }

    .main-content {
      grid-area: main;
      padding: var(--spacing-xl);
      background: var(--bg-primary);
      overflow-y: auto;
    }

    @media (max-width: 768px) {
      .layout {
        grid-template-columns: 1fr;
        grid-template-rows: 64px auto 1fr;
        grid-template-areas:
          "header"
          "sidebar"
          "main";
      }

      .sidebar {
        padding: var(--spacing-sm) 0;
      }

      .nav-menu {
        flex-direction: row;
        justify-content: center;
      }

      .nav-label {
        display: none;
      }
    }
  `]
})
export class Layout {
  sidebarCollapsed = signal<boolean>(false);

  toggleSidebar(): void {
    this.sidebarCollapsed.update((v: boolean) => !v);
  }
}
