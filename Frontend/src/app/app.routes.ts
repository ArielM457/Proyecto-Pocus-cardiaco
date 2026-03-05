import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    redirectTo: 'dashboard',
    pathMatch: 'full'
  },
  {
    path: 'dashboard',
    loadComponent: () => import('./features/dashboard/dashboard').then(m => m.DashboardView)
  },
  {
    path: 'upload',
    loadComponent: () => import('./features/upload/upload').then(m => m.UploadView)
  },
  {
    path: 'results',
    loadComponent: () => import('./features/results/results').then(m => m.ResultsView)
  },
  {
    path: 'report',
    loadComponent: () => import('./features/report-view/report-view').then(m => m.ReportView)
  },
  {
    path: '**',
    redirectTo: 'dashboard'
  }
];
