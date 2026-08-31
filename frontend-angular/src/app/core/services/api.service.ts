import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { Api, Endpoint, ApiAuthConfig, ApiStatistics } from '../models/api.model';
export interface PerformanceTimeline {
  labels: string[];
  response_times: number[];
  success_rates: number[];
  requests_per_second: number[];
}
@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private apiUrl = `${environment.apiUrl}/apis`;
  private endpointsUrl = `${environment.apiUrl}/endpoints`;

  constructor(private http: HttpClient) {}

  // --- API CRUD ---
  getApis(): Observable<Api[]> {
    return this.http.get<Api[]>(`${this.apiUrl}/`);
  }

  getApi(id: number): Observable<Api> {
    return this.http.get<Api>(`${this.apiUrl}/${id}/`);
  }

  createApi(data: Partial<Api>): Observable<Api> {
    return this.http.post<Api>(`${this.apiUrl}/`, data);
  }

  updateApi(id: number, data: Partial<Api>): Observable<Api> {
    return this.http.put<Api>(`${this.apiUrl}/${id}/`, data);
  }

  patchApi(id: number, data: Partial<Api>): Observable<Api> {
    return this.http.patch<Api>(`${this.apiUrl}/${id}/`, data);
  }

  deleteApi(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}/`);
  }

  // --- API STATISTICS ---
  getStatistics(): Observable<ApiStatistics> {
    return this.http.get<ApiStatistics>(`${this.apiUrl}/statistics/`);
  }

  // --- API ENDPOINTS (Custom Actions & Standalone ViewSet) ---
  getApiEndpoints(apiId: number): Observable<Endpoint[]> {
    return this.http.get<Endpoint[]>(`${this.apiUrl}/${apiId}/endpoints/`);
  }

  createEndpointForApi(apiId: number, data: Partial<Endpoint>): Observable<Endpoint> {
    return this.http.post<Endpoint>(`${this.apiUrl}/${apiId}/endpoints/`, data);
  }

//   updateEndpoint(endpointId: number, data: Partial<Endpoint>): Observable<Endpoint> {
//     return this.http.put<Endpoint>(`${this.endpointsUrl}/${endpointId}/`, data);
//   }

//   deleteEndpoint(endpointId: number): Observable<void> {
//     return this.http.delete<void>(`${this.endpointsUrl}/${endpointId}/`);
//   }

// ✅ Utilisation de PATCH et de la route exacte /api/apis/endpoints/{endpointId}/
updateEndpoint(endpointId: number, data: Partial<Endpoint>): Observable<Endpoint> {
  return this.http.patch<Endpoint>(`${this.apiUrl}/endpoints/${endpointId}/`, data);
}

// ✅ Route exacte pour le DELETE /api/apis/endpoints/{endpointId}/
deleteEndpoint(endpointId: number): Observable<void> {
  return this.http.delete<void>(`${this.apiUrl}/endpoints/${endpointId}/`);
}

  // --- API AUTH CONFIG ---
  getAuthConfig(apiId: number): Observable<ApiAuthConfig | null> {
    return this.http.get<ApiAuthConfig | null>(`${this.apiUrl}/${apiId}/auth-config/`);
  }

  createAuthConfig(apiId: number, data: Partial<ApiAuthConfig>): Observable<ApiAuthConfig> {
    return this.http.post<ApiAuthConfig>(`${this.apiUrl}/${apiId}/auth-config/`, data);
  }

  updateAuthConfig(apiId: number, data: Partial<ApiAuthConfig>, isPatch = false): Observable<ApiAuthConfig> {
    if (isPatch) {
      return this.http.patch<ApiAuthConfig>(`${this.apiUrl}/${apiId}/auth-config/`, data);
    }
    return this.http.put<ApiAuthConfig>(`${this.apiUrl}/${apiId}/auth-config/`, data);
  }

  deleteAuthConfig(apiId: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${apiId}/auth-config/`);
  }

  

  getPerformanceTimeline(): Observable<PerformanceTimeline> {
return this.http.get<PerformanceTimeline>(`${this.apiUrl}/metrics/timeline/`);  }


getSpecificPerformanceTimeline(apiId: number): Observable<PerformanceTimeline> {
    return this.http.get<PerformanceTimeline>(`${this.apiUrl}/metrics/api/${apiId}/`);
  }
}