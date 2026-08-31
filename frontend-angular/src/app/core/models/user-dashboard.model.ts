// user-dashboard.model.ts
export interface UserDashboardData {
  id: number;
  username: string;
  email: string;
  nom: string;
  prenom: string;
  full_name: string;
  role: 'ADMIN' | 'UTILISATEUR';
  is_email_verified: boolean;
  auth_provider: 'Google' | 'Password';
  api_calls_count: number;
  created_at: string;
  last_login: string | null;
}

export interface ApiCallResponse {
  message: string;
  total_api_calls: number;
}