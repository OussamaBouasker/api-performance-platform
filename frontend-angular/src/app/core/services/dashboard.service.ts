import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment'; // Utilise la variable d'environnement

export interface DashboardStats {
  total_apis: number;
  total_tests: number;
  success_rate: number;
  anomalies_count: number;
}

@Injectable({
  providedIn: 'root'
})
export class DashboardService {
  private apiUrl = `${environment.apiUrl}/auth/dashboard/user/`; // Ex: http://localhost:8000/api/dashboard/user/

  constructor(private http: HttpClient) {}

  getStats(): Observable<DashboardStats> {
    return this.http.get<DashboardStats>(this.apiUrl);
  }
}