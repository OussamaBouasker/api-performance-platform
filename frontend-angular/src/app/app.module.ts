import { NgModule } from '@angular/core';
import { BrowserModule } from '@angular/platform-browser';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormsModule } from '@angular/forms';
import { provideHttpClient, withInterceptors } from '@angular/common/http';

import { AppRoutingModule } from './app-routing.module';
import { AppComponent } from './app.component';
import { LayoutComponent } from './layout/layout/layout.component';
import { NavbarComponent } from './layout/navbar/navbar.component';
import { SidebarComponent } from './layout/sidebar/sidebar.component';
import { FooterComponent } from './layout/footer/footer.component';

import { LoginComponent } from './pages/auth/login/login.component';
import { RegisterComponent } from './pages/auth/register/register.component';
import { VerifyEmailComponent } from './pages/auth/verify-email/verify-email.component';
import { ResendVerificationComponent } from './pages/auth/resend-verification/resend-verification.component';
import { ForgotPasswordComponent } from './pages/auth/forgot-password/forgot-password.component';
import { ResetPasswordComponent } from './pages/auth/reset-password/reset-password.component';

import { ProfileComponent } from './pages/profile/profile/profile.component';
import { EditProfileComponent } from './pages/profile/edit-profile/edit-profile.component';
import { ChangePasswordComponent } from './pages/profile/change-password/change-password.component';
import { UserListComponent } from './pages/users/user-list/user-list.component';
import { UserDetailsComponent } from './pages/users/user-details/user-details.component';
import { UserEditComponent } from './pages/users/user-edit/user-edit.component';
import { DashboardComponent } from './pages/dashboard/dashboard.component';

import { ApiListComponent } from './pages/api/api-list/api-list.component';
import { ApiFormComponent } from './pages/api/api-form/api-form.component';
import { ApiDetailComponent } from './pages/api/api-detail/api-detail.component';
import { ApiAuthConfigComponent } from './pages/api/api-auth-config/api-auth-config.component';
import { TestCampaignComponent } from './pages/api/components/test-campaign/test-campaign.component';
import { EndpointListComponent } from './pages/api/components/endpoint-list/endpoint-list.component';

import { authInterceptor } from './core/interceptors/auth.interceptor';
import { RouterModule } from '@angular/router';
import { PerformanceDashboardComponent } from './performance-dashboard/performance-dashboard.component';

@NgModule({
  declarations: [
    AppComponent,
    LayoutComponent,
    NavbarComponent,
    SidebarComponent,
    FooterComponent,
    LoginComponent,
    RegisterComponent,
    VerifyEmailComponent,
    ResendVerificationComponent,
    ForgotPasswordComponent,
    ResetPasswordComponent,
    ProfileComponent,
    EditProfileComponent,
    ChangePasswordComponent,
    UserListComponent,
    UserDetailsComponent,
    UserEditComponent,
    DashboardComponent,
    ApiListComponent,
    ApiFormComponent,
    ApiDetailComponent,
    ApiAuthConfigComponent,
    TestCampaignComponent,
    EndpointListComponent,
    PerformanceDashboardComponent
  ],
  imports: [
    BrowserModule,
    RouterModule,
    AppRoutingModule,
    CommonModule,
    ReactiveFormsModule,
    FormsModule
  ],
  providers: [
    provideHttpClient(
      withInterceptors([authInterceptor])
    )
  ],
  bootstrap: [AppComponent]
})
export class AppModule { }