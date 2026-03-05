import { Injectable } from '@angular/core';
import { Observable, finalize } from 'rxjs';
import { ApiService } from './api.service';
import { 
  PredictRequest, 
  PredictResponse,
  ReportRequest,
  ReportResponse 
} from '../../shared/models/prediction.model';

@Injectable({
  providedIn: 'root'
})
export class PredictionService {
  private readonly predictEndpoint = '/predict';
  private readonly reportEndpoint = '/generate-report';

  constructor(private api: ApiService) {}

    predictDVI(patientId: string): Observable<PredictResponse> {
    this.api.setLoading(true);
    
    return this.api.http.post<PredictResponse>(
        `${this.api.baseUrl}${this.predictEndpoint}`,
        { patient_id: patientId }  // solo esto
    ).pipe(
        finalize(() => this.api.setLoading(false))
    );
    }

  generateReport(request: ReportRequest): Observable<ReportResponse> {
    this.api.setLoading(true);
    
    return this.api.http.post<ReportResponse>(
      `${this.api.baseUrl}${this.reportEndpoint}`,
      request
    ).pipe(
      finalize(() => this.api.setLoading(false))
    );
  }
}
