import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';

import { LoginComponent } from './pages/auth/login/login.component';
import { LayoutComponent } from './layout/layout/layout.component';
import { DashboardComponent } from './pages/dashboard/dashboard.component';
import { authGuard } from './core/guards/auth.guard';

import { ProfileComponent } from './pages/profile/profile/profile.component';
import { ChangePasswordComponent } from './pages/profile/change-password/change-password.component';
import { RegisterComponent } from './pages/auth/register/register.component';
import { VerifyEmailComponent } from './pages/auth/verify-email/verify-email.component';
import { ResendVerificationComponent } from './pages/auth/resend-verification/resend-verification.component';


import { ResetPasswordComponent } from './pages/auth/reset-password/reset-password.component';
import { ForgotPasswordComponent } from './pages/auth/forgot-password/forgot-password.component';
import { guestGuard } from './core/guards/guest.guard';
import { EditProfileComponent } from './pages/profile/edit-profile/edit-profile.component';


import { ApiListComponent } from './pages/api/api-list/api-list.component';
import { ApiFormComponent } from './pages/api/api-form/api-form.component';
import { ApiDetailComponent } from './pages/api/api-detail/api-detail.component';
const routes: Routes = [
  {
    path: 'login',
    component: LoginComponent,
    canActivate: [guestGuard]
  },
  {
    path: 'register',
    component: RegisterComponent,
    canActivate: [guestGuard]
  },
  {
    path: 'verify-email',
    component: VerifyEmailComponent,
  },
  {
    path: 'resend-verification',
    component: ResendVerificationComponent,
  },
  {
    path: 'forgot-password',
    component: ForgotPasswordComponent,
    canActivate: [guestGuard]
  },
  {
    path: 'reset-password',
    component: ResetPasswordComponent,
    canActivate: [guestGuard]
  },

  {
    path: '',
    component: LayoutComponent,
    canActivate: [authGuard],
    children: [
      {
        path: 'dashboard',
        component: DashboardComponent
      },

      {
        path: 'edit-profile',
        component: EditProfileComponent
      },
      {
        path: 'profile',
        component: ProfileComponent
      },
      {
        path: 'change-password',
        component: ChangePasswordComponent
      },

      {
    path: 'apis',
    component: ApiListComponent
},
{
    path: 'apis/new',
    component: ApiFormComponent
},
{
    path: 'apis/:id',
    component: ApiDetailComponent
},
{
    path: 'apis/edit/:id',
    component: ApiFormComponent
},

      {
        path: '',
        redirectTo: 'dashboard',
        pathMatch: 'full'
      }
    ]
  },

  {
    path: '**',
    redirectTo: 'dashboard'
  }

];

@NgModule({
  imports: [
    RouterModule.forRoot(routes)
  ],
  exports: [
    RouterModule
  ]
})
export class AppRoutingModule { }