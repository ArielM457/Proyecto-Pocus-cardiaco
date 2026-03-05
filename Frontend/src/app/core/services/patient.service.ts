import { Injectable } from '@angular/core';
import { Observable, finalize } from 'rxjs';
import { ApiService } from './api.service';
import { PatientCreateRequest, PatientCreateResponse } from '../../shared/models/measurement.model';

@Injectable({
  providedIn: 'root'
})
export class PatientService {
  private readonly endpoint = '/patients';

  constructor(private api: ApiService) {}

  registerOrFind(data: PatientCreateRequest): Observable<PatientCreateResponse> {
    this.api.setLoading(true);
    return this.api.http.post<PatientCreateResponse>(
      `${this.api.baseUrl}${this.endpoint}`,
      data
    ).pipe(
      finalize(() => this.api.setLoading(false))
    );
  }

  // Guardar patient_id en localStorage
  savePatientId(patientId: string): void {
    localStorage.setItem('pocus_patient_id', patientId);
  }

  // Leer patient_id desde localStorage
  getPatientId(): string | null {
    return localStorage.getItem('pocus_patient_id');
  }

  clearPatientId(): void {
    localStorage.removeItem('pocus_patient_id');
  }
}