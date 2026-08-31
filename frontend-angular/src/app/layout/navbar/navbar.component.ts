import { Component } from '@angular/core';
import { Router } from '@angular/router';

import { AuthService } from '../../core/services/auth.service';
import { TokenStorageService } from '../../core/services/token-storage.service';
import { User } from '../../core/models/user.model';

@Component({
  selector: 'app-navbar',
  standalone: false,
  templateUrl: './navbar.component.html',
  styleUrl: './navbar.component.css'
})
export class NavbarComponent {

  

  currentUser: User | null;
  isLoggingOut = false;

  constructor(
    private authService: AuthService,
    private tokenStorage: TokenStorageService,
    private router: Router
  ) {
    this.currentUser = this.tokenStorage.getUser();
  }

  get displayName(): string {
    if (!this.currentUser) {
      return 'Utilisateur';
    }

    const fullName = `${this.currentUser.prenom || ''} ${this.currentUser.nom || ''}`.trim();

    return fullName || this.currentUser.username || this.currentUser.email;
  }

  get initials(): string {
    if (!this.currentUser) {
      return 'U';
    }

    const prenomInitial = this.currentUser.prenom?.charAt(0) || '';
    const nomInitial = this.currentUser.nom?.charAt(0) || '';

    const initials = `${prenomInitial}${nomInitial}`.toUpperCase();

    return initials || this.currentUser.username?.charAt(0).toUpperCase() || 'U';
  }

  // logout(): void {
  //   if (this.isLoggingOut) {
  //     return;
  //   }

  //   this.isLoggingOut = true;

  //   this.authService.logout().subscribe({
  //     next: () => {
  //       this.isLoggingOut = false;
  //       this.router.navigate(['/login']);
  //     },

  //     error: () => {
  //       this.isLoggingOut = false;
  //       this.tokenStorage.clear();
  //       this.router.navigate(['/login']);
  //     }
  //   });
  // }

  logout(): void {
  if (this.isLoggingOut) {
    return;
  }

  this.isLoggingOut = true;

  this.authService.logout().subscribe({
    next: () => {
      this.isLoggingOut = false;

      window.google?.accounts.id.disableAutoSelect();

      this.router.navigate(['/login']);
    },

    error: () => {
      this.isLoggingOut = false;

      this.tokenStorage.clear();

      window.google?.accounts.id.disableAutoSelect();

      this.router.navigate(['/login']);
    }
  });
}
}