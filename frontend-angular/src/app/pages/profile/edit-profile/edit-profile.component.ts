import { Component, OnInit } from '@angular/core';
import {
  AbstractControl,
  FormBuilder,
  FormGroup,
  Validators
} from '@angular/forms';
import { Router } from '@angular/router';

import { AuthService } from '../../../core/services/auth.service';
import { TokenStorageService } from '../../../core/services/token-storage.service';
import {
  UpdateProfileRequest,
  User
} from '../../../core/models/user.model';

@Component({
  selector: 'app-edit-profile',
  standalone: false,
  templateUrl: './edit-profile.component.html',
  styleUrl: './edit-profile.component.css'
})
export class EditProfileComponent implements OnInit {

  editProfileForm: FormGroup;

  isLoading = false;
  isLoadingProfile = true;

  successMessage = '';
  errorMessage = '';

  user: User | null = null;

  constructor(
    private formBuilder: FormBuilder,
    private authService: AuthService,
    private tokenStorage: TokenStorageService,
    private router: Router
  ) {
    this.editProfileForm = this.formBuilder.group({
      prenom: [
        '',
        [
          Validators.required,
          Validators.maxLength(150)
        ]
      ],

      nom: [
        '',
        [
          Validators.required,
          Validators.maxLength(150)
        ]
      ],

      username: [
        '',
        [
          Validators.required,
          Validators.maxLength(150)
        ]
      ],

      email: [
        '',
        [
          Validators.required,
          Validators.email
        ]
      ]
    });
  }

  ngOnInit(): void {
    this.loadProfile();
  }

  get prenom(): AbstractControl | null {
    return this.editProfileForm.get('prenom');
  }

  get nom(): AbstractControl | null {
    return this.editProfileForm.get('nom');
  }

  get username(): AbstractControl | null {
    return this.editProfileForm.get('username');
  }

  get email(): AbstractControl | null {
    return this.editProfileForm.get('email');
  }

  loadProfile(): void {
    const storedUser = this.tokenStorage.getUser();

    if (storedUser) {
      this.user = storedUser;

      this.editProfileForm.patchValue({
        prenom: storedUser.prenom,
        nom: storedUser.nom,
        username: storedUser.username,
        email: storedUser.email
      });

      this.isLoadingProfile = false;
      return;
    }

    this.authService.getProfile().subscribe({
      next: (user) => {
        this.user = user;
        this.tokenStorage.saveUser(user);

        this.editProfileForm.patchValue({
          prenom: user.prenom,
          nom: user.nom,
          username: user.username,
          email: user.email
        });

        this.isLoadingProfile = false;
      },

      error: () => {
        this.isLoadingProfile = false;
        this.errorMessage =
          'Impossible de charger les informations du profil.';
      }
    });
  }

  submit(): void {
    this.successMessage = '';
    this.errorMessage = '';

    if (this.editProfileForm.invalid) {
      this.editProfileForm.markAllAsTouched();
      return;
    }

    const request: UpdateProfileRequest = {
      prenom: this.prenom?.value.trim(),
      nom: this.nom?.value.trim(),
      username: this.username?.value.trim(),
      email: this.email?.value.trim()
    };

    this.isLoading = true;

    this.authService.updateProfile(request).subscribe({
      next: (updatedUser) => {
        this.isLoading = false;

        this.user = updatedUser;
        this.tokenStorage.saveUser(updatedUser);

        this.successMessage =
          'Votre profil a été modifié avec succès.';

        setTimeout(() => {
          this.router.navigate(['/profile']);
        }, 1500);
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
      return 'Impossible de modifier le profil.';
    }

    if (typeof response === 'string') {
      return response;
    }

    if (response.detail) {
      return response.detail;
    }

    if (response.email) {
      return this.getFirstMessage(response.email);
    }

    if (response.username) {
      return this.getFirstMessage(response.username);
    }

    if (response.nom) {
      return this.getFirstMessage(response.nom);
    }

    if (response.prenom) {
      return this.getFirstMessage(response.prenom);
    }

    if (response.non_field_errors) {
      return this.getFirstMessage(response.non_field_errors);
    }

    return 'Impossible de modifier le profil. Vérifiez les informations saisies.';
  }

  private getFirstMessage(value: unknown): string {
    if (Array.isArray(value)) {
      return String(value[0]);
    }

    return String(value);
  }
}