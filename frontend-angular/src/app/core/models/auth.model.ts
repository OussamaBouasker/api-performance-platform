import { User } from './user.model';

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: User;
}

export interface RegisterRequest {
  email: string;
  username: string;
  nom: string;
  prenom: string;
  password: string;
  password2: string;
}

export interface RefreshTokenResponse {
  access: string;
  refresh?: string;
}

export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
  new_password2: string;
}

export interface MessageResponse {
  detail: string;
}