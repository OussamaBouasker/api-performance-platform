// src/app/core/services/testing.service.ts

import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { TestCampaign } from '../models/testing.model';
// export interface ResultatTest {
//   id: number;
//   created_at: string;
//   total_requests: number;
//   failed_requests: number;
//   success_rate: number;
//   average_response_time: number;
//   throughput: number;
//   failure_reason?: string;
//   showError?: boolean;
// }

export interface ResultatTest {
  id: number;
  campaign: number;
  total_requests: number;
  failed_requests: number;
  success_rate: number;
  average_response_time: number;
  min_response_time: number;
  max_response_time: number;
  throughput: number;
  error_rate: number;
  failure_reason?: string;
  is_anomaly: boolean;
  confidence_score?: number;
  
  // 🟢 Ajoute ces deux lignes ici :
  ai_report?: string;
  ai_recommendation?: string;
  showError?: boolean;  
  created_at?: string;
  showAiReport?: boolean;
}
@Injectable({
  providedIn: 'root'
})
export class TestingService {
  private baseUrl = `${environment.apiUrl}/testing/campaigns`;

  constructor(private http: HttpClient) {}

  // 1. Créer la campagne de test
  createCampaign(data: TestCampaign): Observable<TestCampaign> {
    return this.http.post<TestCampaign>(`${this.baseUrl}/`, data);
  }

  // 2. Démarrer le test de charge
  startTest(campaignId: number): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/${campaignId}/start/`, {});
  }

  //Récupérer les campagnes associées
  getCampaigns(): Observable<TestCampaign[]> {
    return this.http.get<TestCampaign[]>(`${this.baseUrl}/`);
  }

  // Suppression des camapgnes de test:
  deleteCampaign(campaignId: number): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/${campaignId}/`);
  }


  // 🕒 Récupérer l'historique des résultats pour une campagne spécifique
  getCampaignHistory(campaignId: number): Observable<ResultatTest[]> {
    return this.http.get<ResultatTest[]>(`${this.baseUrl}/${campaignId}/history/`);
  }


}