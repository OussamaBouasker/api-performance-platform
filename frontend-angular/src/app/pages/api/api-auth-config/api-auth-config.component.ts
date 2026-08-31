import { Component, Input, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ApiService } from '../../../core/services/api.service';
import { ApiAuthConfig, AuthType } from '../../../core/models/api.model';

@Component({
  selector: 'app-api-auth-config',
  standalone: false,
  templateUrl: './api-auth-config.component.html',
})
export class ApiAuthConfigComponent implements OnInit {
  @Input({ required: true }) apiId!: number;

  authForm!: FormGroup;
  loading = false;
  saving = false;
  configExists = false;

  readonly AuthType = {
    NONE: 'NONE' as AuthType,
    BEARER_TOKEN: 'BEARER_TOKEN' as AuthType,
    API_KEY: 'API_KEY' as AuthType,
    BASIC_AUTH: 'BASIC_AUTH' as AuthType,
  };

  constructor(
    private fb: FormBuilder,
    private apiService: ApiService
  ) {}

  ngOnInit(): void {
    this.initForm();
    this.loadAuthConfig();
  }

  private initForm(): void {
    this.authForm = this.fb.group({
      auth_type: ['NONE', Validators.required],
      bearer_token: [''],
      api_key_name: [''],
      api_key_value: [''],
      api_key_location: ['HEADER'],
      username: [''],
      password: [''],
    });

    // Ajuster les validations selon l'auth_type choisi
    this.authForm.get('auth_type')?.valueChanges.subscribe((type: AuthType) => {
      this.updateValidators(type);
    });
  }

  private loadAuthConfig(): void {
    this.loading = true;
    this.apiService.getAuthConfig(this.apiId).subscribe({
      next: (config) => {
        if (config) {
          this.configExists = true;
          this.authForm.patchValue(config);
        } else {
          this.configExists = false;
        }
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      },
    });
  }

  private updateValidators(type: AuthType): void {
    const bearerControl = this.authForm.get('bearer_token');
    const apiKeyNameControl = this.authForm.get('api_key_name');
    const apiKeyValueControl = this.authForm.get('api_key_value');
    const usernameControl = this.authForm.get('username');
    const passwordControl = this.authForm.get('password');

    // Réinitialisation des validateurs
    [bearerControl, apiKeyNameControl, apiKeyValueControl, usernameControl, passwordControl].forEach((ctrl) => {
      ctrl?.clearValidators();
      ctrl?.updateValueAndValidity();
    });

    // Application dynamique des validateurs requis (sauf en cas de modification où les valeurs sont '********')
    if (type === 'BEARER_TOKEN' && !this.configExists) {
      bearerControl?.setValidators(Validators.required);
    } else if (type === 'API_KEY' && !this.configExists) {
      apiKeyNameControl?.setValidators(Validators.required);
      apiKeyValueControl?.setValidators(Validators.required);
    } else if (type === 'BASIC_AUTH' && !this.configExists) {
      usernameControl?.setValidators(Validators.required);
      passwordControl?.setValidators(Validators.required);
    }

    this.authForm.updateValueAndValidity();
  }

  submit(): void {
    if (this.authForm.invalid) return;

    this.saving = true;
    const formValue: Partial<ApiAuthConfig> = this.authForm.value;

    // Filtrer les champs masqués "********" pour ne pas écraser les données réelles en backend
    const payload: Partial<ApiAuthConfig> = { ...formValue };
    if (payload.bearer_token === '********') delete payload.bearer_token;
    if (payload.api_key_value === '********') delete payload.api_key_value;
    if (payload.password === '********') delete payload.password;

    const request$ = this.configExists
      ? this.apiService.updateAuthConfig(this.apiId, payload, true) // PATCH
      : this.apiService.createAuthConfig(this.apiId, payload);      // POST

    request$.subscribe({
      next: (res) => {
        this.configExists = true;
        this.saving = false;
        this.authForm.patchValue(res);
        alert('Configuration d\'authentification enregistrée !');
      },
      error: (err) => {
        console.error(err);
        this.saving = false;
      },
    });
  }

  deleteConfig(): void {
    if (!confirm('Voulez-vous supprimer la configuration d\'authentification ?')) return;

    this.saving = true;
    this.apiService.deleteAuthConfig(this.apiId).subscribe({
      next: () => {
        this.configExists = false;
        this.saving = false;
        this.authForm.reset({ auth_type: 'NONE', api_key_location: 'HEADER' });
      },
      error: (err) => {
        console.error(err);
        this.saving = false;
      },
    });
  }
}