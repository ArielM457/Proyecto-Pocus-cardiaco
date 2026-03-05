import { Injectable } from '@angular/core';
import { Observable, finalize } from 'rxjs';
import { ApiService } from './api.service';
import { UploadResponse } from '../../shared/models/measurement.model';

@Injectable({
  providedIn: 'root'
})
export class UploadService {
  private readonly endpoint = '/upload-image';

  constructor(private api: ApiService) {}

  uploadImage(file: File, patientId?: string): Observable<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    
    if (patientId) {
      formData.append('patient_id', patientId);
    }

    this.api.setLoading(true);
    
    return this.api.http.post<UploadResponse>(
      `${this.api.baseUrl}${this.endpoint}`,
      formData
    ).pipe(
      finalize(() => this.api.setLoading(false))
    );
  }
}
