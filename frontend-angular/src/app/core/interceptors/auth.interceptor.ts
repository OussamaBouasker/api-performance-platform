import {
  HttpInterceptorFn
} from '@angular/common/http';

import { inject } from '@angular/core';

import { environment } from '../../../environments/environment';

import { TokenStorageService } from '../services/token-storage.service';

export const authInterceptor: HttpInterceptorFn = (
  request,
  next
) => {
  const tokenStorage = inject(TokenStorageService);

  const accessToken =
    tokenStorage.getAccessToken();

  const isBackendRequest =
    request.url.startsWith(environment.apiUrl);

  const isPublicRequest =
    request.url.includes('/auth/login/') ||
    request.url.includes('/auth/register/') ||
    request.url.includes('/auth/token/refresh/') ||
    request.url.includes('/auth/password-reset/') ||
    request.url.includes('/auth/resend-verification/') ||
    request.url.includes('/auth/verify-email/') ||
    request.url.includes('/auth/google/');

  if (
    accessToken &&
    isBackendRequest &&
    !isPublicRequest
  ) {
    const authenticatedRequest = request.clone({
      setHeaders: {
        Authorization: `Bearer ${accessToken}`
      }
    });

    return next(authenticatedRequest);
  }

  return next(request);
};