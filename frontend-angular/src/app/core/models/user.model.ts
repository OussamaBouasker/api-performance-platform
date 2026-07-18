export type UserRole = 'ADMIN' | 'UTILISATEUR';

export interface User {
  id: number;
  email: string;
  username: string;
  nom: string;
  prenom: string;
  role: UserRole;
  is_email_verified: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface UpdateProfileRequest {
  email: string;
  username: string;
  nom: string;
  prenom: string;
}