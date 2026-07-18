import {
  Component,
  OnInit
} from '@angular/core';

import { Router } from '@angular/router';

import { AuthService } from '../../../core/services/auth.service';
import { TokenStorageService } from '../../../core/services/token-storage.service';
import { User } from '../../../core/models/user.model';

@Component({
  selector: 'app-profile',
  standalone: false,
  templateUrl: './profile.component.html',
  styleUrl: './profile.component.css'
})
export class ProfileComponent implements OnInit {

  user: User | null = null;

  isLoading = true;
  errorMessage = '';

  constructor(
    private authService: AuthService,
    private tokenStorage: TokenStorageService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.loadProfile();
  }

  loadProfile(): void {
    this.isLoading = true;
    this.errorMessage = '';

    this.authService.getProfile().subscribe({
      next: (user) => {
        this.user = user;

        // Mettre à jour les données stockées localement.
        this.tokenStorage.saveUser(user);

        this.isLoading = false;
      },

      error: (error) => {
        this.isLoading = false;

        if (error.status === 401) {
          this.errorMessage =
            'Votre session a expiré. Veuillez vous reconnecter.';

          this.tokenStorage.clear();

          setTimeout(() => {
            this.router.navigate(['/login']);
          }, 1500);

          return;
        }

        this.errorMessage =
          'Impossible de charger les informations du profil.';
      }
    });
  }
}