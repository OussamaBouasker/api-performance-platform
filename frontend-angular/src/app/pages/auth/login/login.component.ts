import {
  AfterViewInit,
  Component,
  ElementRef,
  NgZone,
  ViewChild
} from '@angular/core';

import {
  FormBuilder,
  FormGroup,
  Validators
} from '@angular/forms';

import { Router } from '@angular/router';

import { AuthService } from '../../../core/services/auth.service';
import { environment } from '../../../../environments/environment';

@Component({
  selector: 'app-login',
  standalone: false,
  templateUrl: './login.component.html',
  styleUrl: './login.component.css'
})
export class LoginComponent implements AfterViewInit {

  @ViewChild('googleButton')
  googleButton!: ElementRef<HTMLDivElement>;

  loginForm: FormGroup;

  isLoading = false;
  googleLoading = false;

  showPassword = false;
  errorMessage = '';

  constructor(
    private formBuilder: FormBuilder,
    private authService: AuthService,
    private router: Router,
    private ngZone: NgZone
  ) {
    this.loginForm = this.formBuilder.group({
      email: [
        '',
        [
          Validators.required,
          Validators.email
        ]
      ],

      password: [
        '',
        [
          Validators.required,
          Validators.minLength(6)
        ]
      ],

      rememberMe: [false]
    });
  }

  ngAfterViewInit(): void {
    this.initializeGoogleButton();
  }

  get emailControl() {
    return this.loginForm.get('email');
  }

  get passwordControl() {
    return this.loginForm.get('password');
  }

  togglePasswordVisibility(): void {
    this.showPassword = !this.showPassword;
  }

  onSubmit(): void {
    this.errorMessage = '';

    if (this.loginForm.invalid) {
      this.loginForm.markAllAsTouched();
      return;
    }

    this.isLoading = true;

    const loginData = {
      email: this.loginForm.value.email,
      password: this.loginForm.value.password
    };

    this.authService.login(loginData).subscribe({
      next: () => {
        this.isLoading = false;
        this.router.navigate(['/dashboard']);
      },

      error: (error) => {
        this.isLoading = false;

        if (error.status === 0) {
          this.errorMessage =
            'Impossible de contacter le serveur. Vérifiez que Django est démarré.';
          return;
        }

        this.errorMessage =
          error?.error?.non_field_errors?.[0] ||
          error?.error?.detail ||
          error?.error?.email?.[0] ||
          'Adresse email ou mot de passe incorrect.';
      }
    });
  }
private initializeGoogleButton(): void {
  const renderButton = (): void => {
    if (
      !window.google ||
      !this.googleButton?.nativeElement
    ) {
      return;
    }

    /*
     * État global conservé même lorsque Angular détruit
     * puis recrée LoginComponent après un logout.
     */
    const googleWindow = window as typeof window & {
      googleIdentityInitialized?: boolean;
      googleCredentialHandler?: (
        response: GoogleCredentialResponse
      ) => void;
    };

    /*
     * Le callback doit toujours pointer vers l’instance
     * actuelle de LoginComponent.
     */
    googleWindow.googleCredentialHandler = (
      response: GoogleCredentialResponse
    ): void => {
      this.ngZone.run(() => {
        this.handleGoogleCredential(response);
      });
    };

    /*
     * Initialise Google une seule fois pendant toute
     * la durée de vie de la page.
     */
    if (!googleWindow.googleIdentityInitialized) {
      window.google.accounts.id.initialize({
        client_id: environment.googleClientId,

        callback: (
          response: GoogleCredentialResponse
        ): void => {
          googleWindow.googleCredentialHandler?.(response);
        }
      });

      googleWindow.googleIdentityInitialized = true;
    }

    /*
     * Le bouton peut être rendu à nouveau lorsque
     * LoginComponent est recréé.
     */
    this.googleButton.nativeElement.innerHTML = '';

    window.google.accounts.id.renderButton(
      this.googleButton.nativeElement,
      {
        type: 'standard',
        theme: 'outline',
        size: 'large',
        text: 'continue_with',
        shape: 'rectangular',
        width: 360,
        logo_alignment: 'left'
        
      }
    );
  };

  if (window.google) {
    renderButton();
    return;
  }

  const intervalId = window.setInterval(() => {
    if (window.google) {
      window.clearInterval(intervalId);
      renderButton();
    }
  }, 100);

  window.setTimeout(() => {
    window.clearInterval(intervalId);

    if (!window.google) {
      this.ngZone.run(() => {
        this.errorMessage =
          'Le service de connexion Google est indisponible.';
      });
    }
  }, 5000);
}

  private handleGoogleCredential(
    response: GoogleCredentialResponse
  ): void {
    this.errorMessage = '';

    if (!response.credential) {
      this.errorMessage =
        'Google n’a pas retourné de jeton valide.';
      return;
    }

    this.googleLoading = true;

    this.authService
      .googleLogin(response.credential)
      .subscribe({
        next: () => {
          this.googleLoading = false;
          this.router.navigate(['/dashboard']);
        },

        error: (error) => {
          this.googleLoading = false;

          if (error.status === 0) {
            this.errorMessage =
              'Impossible de contacter le serveur Django.';
            return;
          }

          this.errorMessage =
            error?.error?.detail ||
            'La connexion avec Google a échoué.';
        }
      });
  }
}