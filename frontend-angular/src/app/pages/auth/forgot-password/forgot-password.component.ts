import { Component } from '@angular/core';
import {
  FormBuilder,
  FormGroup,
  Validators
} from '@angular/forms';

import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-forgot-password',
  standalone: false,
  templateUrl: './forgot-password.component.html',
  styleUrl: './forgot-password.component.css'
})
export class ForgotPasswordComponent {

  forgotPasswordForm: FormGroup;

  isLoading = false;
  errorMessage = '';
  successMessage = '';

  constructor(
    private formBuilder: FormBuilder,
    private authService: AuthService
  ) {
    this.forgotPasswordForm = this.formBuilder.group({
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
    return this.forgotPasswordForm.get('email');
  }

  onSubmit(): void {
    this.errorMessage = '';
    this.successMessage = '';

    if (this.forgotPasswordForm.invalid) {
      this.forgotPasswordForm.markAllAsTouched();
      return;
    }

    this.isLoading = true;

    const email =
      this.forgotPasswordForm.value.email.trim();

    this.authService.forgotPassword(email).subscribe({
      next: (response) => {
        this.isLoading = false;

        this.successMessage =
          response.detail ||
          'Un email de réinitialisation a été envoyé.';
      },

      error: (error) => {
        this.isLoading = false;

        this.errorMessage =
          error?.error?.detail ||
          'Impossible d’envoyer l’email de réinitialisation.';
      }
    });
  }
}