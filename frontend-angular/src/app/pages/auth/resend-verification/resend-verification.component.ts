import { Component } from '@angular/core';
import {
  FormBuilder,
  FormGroup,
  Validators
} from '@angular/forms';

import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-resend-verification',
  standalone: false,
  templateUrl: './resend-verification.component.html',
  styleUrl: './resend-verification.component.css'
})
export class ResendVerificationComponent {

  resendForm: FormGroup;

  isLoading = false;
  errorMessage = '';
  successMessage = '';

  constructor(
    private formBuilder: FormBuilder,
    private authService: AuthService
  ) {
    this.resendForm = this.formBuilder.group({
      email: [
        '',
        [
          Validators.required,
          Validators.email
        ]
      ]
    });
  }

  get emailControl() {
    return this.resendForm.get('email');
  }

  onSubmit(): void {
    this.errorMessage = '';
    this.successMessage = '';

    if (this.resendForm.invalid) {
      this.resendForm.markAllAsTouched();
      return;
    }

    this.isLoading = true;

    const email = this.resendForm.value.email.trim();

    this.authService.resendVerification(email).subscribe({
      next: (response) => {
        this.isLoading = false;
        this.successMessage =
          response.detail ||
          'Un nouvel email de vérification a été envoyé.';
      },

      error: (error) => {
        this.isLoading = false;

        this.errorMessage =
          error?.error?.detail ||
          'Impossible de renvoyer l’email de vérification.';
      }
    });
  }
}