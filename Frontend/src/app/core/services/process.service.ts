import { Injectable } from '@angular/core';
import { Observable, finalize } from 'rxjs';
import { ApiService } from './api.service';
import { 
  ProcessImageRequest, 
  ProcessImageResponse 
} from '../../shared/models/measurement.model';

@Injectable({
  providedIn: 'root'
})
export class ProcessService {
  private readonly endpoint = '/process-image';

  constructor(private api: ApiService) {}

  processImage(request: ProcessImageRequest): Observable<ProcessImageResponse> {
    this.api.setLoading(true);
    
    return this.api.http.post<ProcessImageResponse>(
      `${this.api.baseUrl}${this.endpoint}`,
      request
    ).pipe(
      finalize(() => this.api.setLoading(false))
    );
  }
}
