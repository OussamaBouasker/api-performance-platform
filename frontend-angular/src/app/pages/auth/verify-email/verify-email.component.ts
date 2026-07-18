import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';

import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-verify-email',
  standalone: false,
  templateUrl: './verify-email.component.html',
  styleUrl: './verify-email.component.css'
})
export class VerifyEmailComponent implements OnInit {

  isLoading = true;
  isSuccess = false;
  message = '';

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private authService: AuthService
  ) {}

  ngOnInit(): void {
    const token = this.route.snapshot.queryParamMap.get('token');

    if (!token) {
      this.isLoading = false;
      this.message = 'Token de vérification manquant.';
      return;
    }

    this.authService.verifyEmail(token).subscribe({
      next: () => {
        this.isLoading = false;
        this.isSuccess = true;
        this.message = 'Votre adresse email a été vérifiée avec succès.';

        setTimeout(() => {
          this.router.navigate(['/login']);
        }, 2500);
      },

      error: (error) => {
        this.isLoading = false;
        this.isSuccess = false;

        this.message =
          error?.error?.detail ||
          'Le lien de vérification est invalide ou expiré.';
      }
    });
  }
}