import { Injectable } from '@angular/core';
import { Observable, finalize } from 'rxjs';
import { ApiService } from './api.service';
import { ChatRequest, ChatResponse } from '../../shared/models/prediction.model';

@Injectable({ providedIn: 'root' })
export class ChatService {
  private readonly endpoint = '/chat';

  constructor(private api: ApiService) {}

  sendMessage(request: ChatRequest): Observable<ChatResponse> {
    return this.api.http.post<ChatResponse>(
      `${this.api.baseUrl}${this.endpoint}`,
      request
    );
  }
}