import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { ApiService } from '../../../core/services/api.service';
import { Api } from '../../../core/models/api.model';

@Component({
  selector: 'app-api-form',
  standalone: false,
  templateUrl: './api-form.component.html',
  styleUrls: ['./api-form.component.css']
})
export class ApiFormComponent implements OnInit {
  apiForm!: FormGroup;
  loading = false;
  isEditMode = false;
  apiId?: number;

  constructor(
    private fb: FormBuilder,
    private apiService: ApiService,
    private router: Router,
    private route: ActivatedRoute
  ) {}

  ngOnInit(): void {
    this.initForm();

    this.apiId = Number(this.route.snapshot.paramMap.get('id'));
    if (this.apiId) {
      this.isEditMode = true;
      this.loadApiData(this.apiId);
    }
  }

  private initForm(): void {
    this.apiForm = this.fb.group({
      name: ['', Validators.required],
      base_url: ['', [Validators.required, Validators.pattern('https?://.+')]],
      description: [''],
      status: ['ACTIVE', Validators.required]
    });
  }

  private loadApiData(id: number): void {
    this.loading = true;
    this.apiService.getApi(id).subscribe({
      next: (api) => {
        this.apiForm.patchValue({
          name: api.name,
          base_url: api.base_url,
          description: api.description,
          status: api.status
        });
        this.loading = false;
      },
      error: () => {
        this.loading = false;
        this.router.navigate(['/apis']);
      }
    });
  }

  // Dans api-form.component.ts
// submit() {
//   if (this.apiForm.invalid) return;

//   this.loading = true;
//   this.apiService.createApi(this.apiForm.value).subscribe({
//     next: () => this.router.navigate(['/apis']),
//     error: (errorResponse) => {
//       this.loading = false;
      
//       // Récupération automatique des erreurs renvoyées par DRF
//       const serverErrors = errorResponse.error;
//       if (typeof serverErrors === 'object') {
//         Object.keys(serverErrors).forEach(field => {
//           const formControl = this.apiForm.get(field);
//           if (formControl) {
//             formControl.setErrors({ serverError: serverErrors[field][0] });
//           }
//         });
//       }
//     }
//   });
// }

submit() {
  if (this.apiForm.invalid) return;

  this.loading = true;

  // Si on est en mode édition, on fait un PUT/PATCH vers l'API existante
  const request$ = (this.isEditMode && this.apiId)
    ? this.apiService.updateApi(this.apiId, this.apiForm.value)
    : this.apiService.createApi(this.apiForm.value);

  request$.subscribe({
    next: () => this.router.navigate(['/apis']),
    error: (errorResponse) => {
      this.loading = false;
      
      // Récupération automatique des erreurs renvoyées par DRF
      const serverErrors = errorResponse.error;
      if (typeof serverErrors === 'object') {
        Object.keys(serverErrors).forEach(field => {
          const formControl = this.apiForm.get(field);
          if (formControl) {
            formControl.setErrors({ serverError: serverErrors[field][0] });
          }
        });
      }
    }
  });
}
}