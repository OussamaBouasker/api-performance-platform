export type ApiStatus = 'ACTIVE' | 'INACTIVE' | 'TESTING';
export type HttpMethod = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
export type AuthType = 'NONE' | 'BEARER_TOKEN' | 'API_KEY' | 'BASIC_AUTH';
export type ApiKeyLocation = 'HEADER' | 'QUERY';

export interface Api {
  id: number;
  user: number;
  name: string;
  description: string;
  base_url: string;
  status: ApiStatus;
  created_at: string;
  updated_at: string;
}

export interface ApiCreateRequest {
  name: string;
  base_url: string;
  description?: string;
  status: ApiStatus;
}

export interface ApiUpdateRequest {
  name: string;
  base_url: string;
  description?: string;
  status: ApiStatus;
}


export interface Endpoint {
  id?: number;
  api?: number;
  name: string;
  path: string;
  method: HttpMethod;
  description?: string;
  expected_status_code: number;
  headers?: Record<string, string>;
  body?: Record<string, any> | null;
  requires_auth: boolean;
  created_at?: string;
  updated_at?: string;
}
export interface ApiAuthConfig {
  id?: number;
  api?: number;
  auth_type: AuthType;
  bearer_token?: string;
  api_key_name?: string;
  api_key_value?: string;
  api_key_location?: ApiKeyLocation;
  username?: string;
  password?: string;
  created_at?: string;
  updated_at?: string;
}

export interface ApiStatistics {
  // Ajoutez les propriétés selon le retour exact de votre fonction service backend get_api_statistics
  total_apis?: number;
  active_apis?: number;
  [key: string]: any;
}


