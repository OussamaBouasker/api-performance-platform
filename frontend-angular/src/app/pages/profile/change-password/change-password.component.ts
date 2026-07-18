import { Component } from '@angular/core';
import {
  AbstractControl,
  FormBuilder,
  FormGroup,
  ValidationErrors,
  Validators
} from '@angular/forms';
import { Router } from '@angular/router';

import { AuthService } from '../../../core/services/auth.service';
import { TokenStorageService } from '../../../core/services/token-storage.service';
import { ChangePasswordRequest } from '../../../core/models/auth.model';

@Component({
  selector: 'app-change-password',
  standalone: false,
  templateUrl: './change-password.component.html',
  styleUrl: './change-password.component.css'
})
export class ChangePasswordComponent {

  changePasswordForm: FormGroup;

  isLoading = false;

  successMessage = '';
  errorMessage = '';

  showOldPassword = false;
  showNewPassword = false;
  showConfirmPassword = false;

  constructor(
    private formBuilder: FormBuilder,
    private authService: AuthService,
    private tokenStorage: TokenStorageService,
    private router: Router
  ) {
    this.changePasswordForm = this.formBuilder.group(
      {
        oldPassword: [
          '',
          [
            Validators.required
          ]
        ],

        newPassword: [
          '',
          [
            Validators.required,
            Validators.minLength(8)
          ]
        ],

        confirmPassword: [
          '',
          [
            Validators.required
          ]
        ]
      },
      {
        validators: [
          this.passwordsMatchValidator,
          this.differentPasswordValidator
        ]
      }
    );
  }

  get oldPassword(): AbstractControl | null {
    return this.changePasswordForm.get('oldPassword');
  }

  get newPassword(): AbstractControl | null {
    return this.changePasswordForm.get('newPassword');
  }

  get confirmPassword(): AbstractControl | null {
    return this.changePasswordForm.get('confirmPassword');
  }

  passwordsMatchValidator(
    form: AbstractControl
  ): ValidationErrors | null {

    const newPassword = form.get('newPassword')?.value;
    const confirmPassword = form.get('confirmPassword')?.value;

    if (!newPassword || !confirmPassword) {
      return null;
    }

    return newPassword === confirmPassword
      ? null
      : { passwordsMismatch: true };
  }

  differentPasswordValidator(
    form: AbstractControl
  ): ValidationErrors | null {

    const oldPassword = form.get('oldPassword')?.value;
    const newPassword = form.get('newPassword')?.value;

    if (!oldPassword || !newPassword) {
      return null;
    }

    return oldPassword !== newPassword
      ? null
      : { samePassword: true };
  }

  toggleOldPassword(): void {
    this.showOldPassword = !this.showOldPassword;
  }

  toggleNewPassword(): void {
    this.showNewPassword = !this.showNewPassword;
  }

  toggleConfirmPassword(): void {
    this.showConfirmPassword = !this.showConfirmPassword;
  }

  submit(): void {
    this.successMessage = '';
    this.errorMessage = '';

    if (this.changePasswordForm.invalid) {
      this.changePasswordForm.markAllAsTouched();
      return;
    }

    const request: ChangePasswordRequest = {
      old_password: this.oldPassword?.value,
      new_password: this.newPassword?.value,
      new_password2: this.confirmPassword?.value
    };

    this.isLoading = true;

    this.authService.changePassword(request).subscribe({
      next: (response) => {
        this.isLoading = false;

        this.successMessage =
          response.detail ||
          'Mot de passe modifié avec succès.';

        this.changePasswordForm.reset();

        setTimeout(() => {
          this.tokenStorage.clear();
          this.router.navigate(['/login']);
        }, 1800);
      },

      error: (error) => {
        this.isLoading = false;
        this.errorMessage = this.extractErrorMessage(error);
      }
    });
  }

  cancel(): void {
    this.router.navigate(['/profile']);
  }

  private extractErrorMessage(error: any): string {
    const response = error?.error;

    if (!response) {
      return 'Impossible de modifier le mot de passe.';
    }

    if (typeof response === 'string') {
      return response;
    }

    if (response.detail) {
      return response.detail;
    }

    if (response.old_password) {
      return this.getFirstMessage(response.old_password);
    }

    if (response.new_password) {
      return this.getFirstMessage(response.new_password);
    }

    if (response.new_password2) {
      return this.getFirstMessage(response.new_password2);
    }

    if (response.non_field_errors) {
      return this.getFirstMessage(response.non_field_errors);
    }

    return 'Impossible de modifier le mot de passe. Vérifiez les informations saisies.';
  }

  private getFirstMessage(value: unknown): string {
    if (Array.isArray(value)) {
      return String(value[0]);
    }

    return String(value);
  }
}