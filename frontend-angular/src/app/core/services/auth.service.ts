import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';

import { environment } from '../../../environments/environment';
import {
  LoginRequest,
  LoginResponse,
  RegisterRequest,
  RefreshTokenResponse,
    MessageResponse,
      ChangePasswordRequest,
      


} from '../models/auth.model';
import { User } from '../models/user.model';
import { TokenStorageService } from './token-storage.service';
import {
  UpdateProfileRequest,
} from '../models/user.model';

@Injectable({
  providedIn: 'root'
})
export class AuthService {

  private readonly authUrl = `${environment.apiUrl}/auth`;

  constructor(
    private http: HttpClient,
    private tokenStorage: TokenStorageService
  ) {}

  login(data: LoginRequest): Observable<LoginResponse> {
    return this.http
      .post<LoginResponse>(
        `${this.authUrl}/login/`,
        data
      )
      .pipe(
        tap((response) => {
          this.tokenStorage.saveAccessToken(response.access);
          this.tokenStorage.saveRefreshToken(response.refresh);
          this.tokenStorage.saveUser(response.user);
        })
      );
  }

  register(data: RegisterRequest): Observable<User> {
    return this.http.post<User>(
      `${this.authUrl}/register/`,
      data
    );
  }

  refreshToken(): Observable<RefreshTokenResponse> {
    const refresh = this.tokenStorage.getRefreshToken();

    return this.http
      .post<RefreshTokenResponse>(
        `${this.authUrl}/token/refresh/`,
        { refresh }
      )
      .pipe(
        tap((response) => {
          this.tokenStorage.saveAccessToken(response.access);

          if (response.refresh) {
            this.tokenStorage.saveRefreshToken(response.refresh);
          }
        })
      );
  }

  getProfile(): Observable<User> {
    return this.http.get<User>(
      `${this.authUrl}/profile/`
    );
  }

  logout(): Observable<void> {
    const refresh = this.tokenStorage.getRefreshToken();

    return this.http
      .post<void>(
        `${this.authUrl}/logout/`,
        { refresh }
      )
      .pipe(
        tap(() => {
          this.tokenStorage.clear();
        })
      );
  }

  isAuthenticated(): boolean {
    return this.tokenStorage.isAuthenticated();
  }

  getCurrentUser(): User | null {
    return this.tokenStorage.getUser();
  }

  verifyEmail(token: string): Observable<User> {
  const encodedToken = encodeURIComponent(token);

  return this.http.get<User>(
    `${this.authUrl}/verify-email/${encodedToken}/`
  );
}

resendVerification(email: string): Observable<{ detail: string }> {
  return this.http.post<{ detail: string }>(
    `${this.authUrl}/resend-verification/`,
    { email }
  );
}

forgotPassword(email: string): Observable<{ detail: string }> {
  return this.http.post<{ detail: string }>(
    `${this.authUrl}/password-reset/request/`,
    { email }
  );
}

resetPassword(
  token: string,
  newPassword: string,
  confirmPassword: string
): Observable<{ detail: string }> {
  return this.http.post<{ detail: string }>(
    `${this.authUrl}/password-reset/confirm/`,
    {
      token,
      new_password: newPassword,
      confirm_password: confirmPassword
    }
  );
}

changePassword(
  data: ChangePasswordRequest
): Observable<MessageResponse> {
  return this.http.post<MessageResponse>(
    `${this.authUrl}/change-password/`,
    data
  );
}
updateProfile(
  data: UpdateProfileRequest
): Observable<User> {
  return this.http.put<User>(
    `${this.authUrl}/profile/update/`,
    data
  );
}



googleLogin(idToken: string): Observable<LoginResponse> {
  return this.http.post<LoginResponse>(
    `${this.authUrl}/google/`,
    {
      id_token: idToken
    }
  ).pipe(
    tap((response) => {
      this.tokenStorage.saveAccessToken(response.access);
      this.tokenStorage.saveRefreshToken(response.refresh);
      this.tokenStorage.saveUser(response.user);
    })
  );
}

}

