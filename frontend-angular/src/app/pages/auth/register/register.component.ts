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
import { RegisterRequest } from '../../../core/models/auth.model';

@Component({
  selector: 'app-register',
  standalone: false,
  templateUrl: './register.component.html',
  styleUrl: './register.component.css'
})
export class RegisterComponent {

  registerForm: FormGroup;

  isLoading = false;
  showPassword = false;
  showPassword2 = false;

  errorMessage = '';
  successMessage = '';

  constructor(
    private formBuilder: FormBuilder,
    private authService: AuthService,
    private router: Router
  ) {
    this.registerForm = this.formBuilder.group(
      {
        prenom: ['', [Validators.required, Validators.maxLength(150)]],
        nom: ['', [Validators.required, Validators.maxLength(150)]],
        username: [
          '',
          [
            Validators.required,
            Validators.minLength(3),
            Validators.maxLength(150)
          ]
        ],
        email: ['', [Validators.required, Validators.email]],
        password: ['', [Validators.required, Validators.minLength(8)]],
        password2: ['', [Validators.required]]
      },
      {
        validators: this.passwordsMatchValidator
      }
    );
  }

  get prenomControl(): AbstractControl | null {
    return this.registerForm.get('prenom');
  }

  get nomControl(): AbstractControl | null {
    return this.registerForm.get('nom');
  }

  get usernameControl(): AbstractControl | null {
    return this.registerForm.get('username');
  }

  get emailControl(): AbstractControl | null {
    return this.registerForm.get('email');
  }

  get passwordControl(): AbstractControl | null {
    return this.registerForm.get('password');
  }

  get password2Control(): AbstractControl | null {
    return this.registerForm.get('password2');
  }

  private passwordsMatchValidator(
    control: AbstractControl
  ): ValidationErrors | null {
    const password = control.get('password')?.value;
    const password2 = control.get('password2')?.value;

    return password === password2
      ? null
      : { passwordsMismatch: true };
  }

  togglePassword(): void {
    this.showPassword = !this.showPassword;
  }

  togglePassword2(): void {
    this.showPassword2 = !this.showPassword2;
  }

  onSubmit(): void {
    this.errorMessage = '';
    this.successMessage = '';

    if (this.registerForm.invalid) {
      this.registerForm.markAllAsTouched();
      return;
    }

    const data: RegisterRequest = {
      prenom: this.registerForm.value.prenom.trim(),
      nom: this.registerForm.value.nom.trim(),
      username: this.registerForm.value.username.trim(),
      email: this.registerForm.value.email.trim(),
      password: this.registerForm.value.password,
      password2: this.registerForm.value.password2
    };

    this.isLoading = true;

    this.authService.register(data).subscribe({
      next: () => {
        this.isLoading = false;

        this.successMessage =
          'Compte créé avec succès. Vérifiez votre adresse email avant de vous connecter.';

        this.registerForm.reset();

        setTimeout(() => {
          this.router.navigate(['/login']);
        }, 2500);
      },

      error: (error) => {
        this.isLoading = false;
        this.errorMessage = this.extractErrorMessage(error);
      }
    });
  }

  private extractErrorMessage(error: any): string {
    if (error.status === 0) {
      return 'Impossible de contacter le serveur Django.';
    }

    const response = error?.error;

    return (
      response?.email?.[0] ||
      response?.username?.[0] ||
      response?.password?.[0] ||
      response?.password2?.[0] ||
      response?.non_field_errors?.[0] ||
      response?.detail ||
      'Impossible de créer le compte.'
    );
  }
}