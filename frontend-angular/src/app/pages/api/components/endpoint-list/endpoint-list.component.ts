import { Component, Input, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ApiService } from '../../../../core/services/api.service';
import { Endpoint } from '../../../../core/models/api.model';

@Component({
  selector: 'app-endpoint-list',
  standalone: false,
  templateUrl: './endpoint-list.component.html'
})
export class EndpointListComponent implements OnInit {
  @Input({ required: true }) apiId!: number;

  endpoints: Endpoint[] = [];
  endpointForm!: FormGroup;
  loading = false;
  saving = false;
  showForm = false;
  selectedEndpointId?: number;

  // ID pour l'édition et la suppression
  endpointToDeleteId?: number;

  readonly methods = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'];

  constructor(
    private fb: FormBuilder,
    private apiService: ApiService
  ) {}

  ngOnInit(): void {
    this.initForm();
    this.loadEndpoints();
  }

  private initForm(): void {
    this.endpointForm = this.fb.group({
      name: ['', Validators.required],
      path: ['', [Validators.required, Validators.pattern(/^\/.*$/)]],
      method: ['GET', Validators.required],
      description: [''],
      expected_status_code: [200, [Validators.required, Validators.min(100), Validators.max(599)]],
      requires_auth: [true],
      body: ['']
    });
  }

  loadEndpoints(): void {
    this.loading = true;
    this.apiService.getApiEndpoints(this.apiId).subscribe({
      next: (data) => {
        this.endpoints = data;
        this.loading = false;
      },
      error: (err: unknown) => {
        console.error(err);
        this.loading = false;
      }
    });
  }

  openCreateForm(): void {
    this.selectedEndpointId = undefined;
    this.endpointForm.reset({
      method: 'GET',
      expected_status_code: 200,
      requires_auth: true
    });
    this.showForm = true;
  }

openEditForm(endpoint: Endpoint): void {
  this.selectedEndpointId = endpoint.id;
  
  // Formatage du JSON pour affichage dans le textarea
  let bodyString = '';
  if (endpoint.body) {
    if (typeof endpoint.body === 'object') {
      bodyString = JSON.stringify(endpoint.body, null, 2);
    } else {
      bodyString = endpoint.body;
    }
  }

  this.endpointForm.patchValue({
    name: endpoint.name,
    path: endpoint.path,
    method: endpoint.method,
    description: endpoint.description || '',
    expected_status_code: endpoint.expected_status_code,
    requires_auth: endpoint.requires_auth,
    body: bodyString
  });
  
  this.showForm = true;
}

  // submitForm(): void {
  //   if (this.endpointForm.invalid) return;

  //   this.saving = true;
  //   const payload = {
  //     ...this.endpointForm.value,
  //     api: this.apiId
  //   };

  //   // CORRECTION ICI: Alignement sur les signatures exactes de ApiService
  //   const request$ = this.selectedEndpointId
  //     ? this.apiService.updateEndpoint(this.selectedEndpointId, payload)
  //     : this.apiService.createEndpointForApi(this.apiId, payload);

  //   request$.subscribe({
  //     next: () => {
  //       this.saving = false;
  //       this.showForm = false;
  //       this.loadEndpoints();
  //     },
  //     error: (err: unknown) => {
  //       console.error(err);
  //       this.saving = false;
  //     }
  //   });
  // }

// submitForm(): void {
//   if (this.endpointForm.invalid) return;

//   this.saving = true;

//   // ✅ On garantit que headers et body sont toujours présentés (au moins sous forme d'objets vides)
//   const formValues = this.endpointForm.value;
  
//   const payload: Partial<Endpoint> = {
//     name: formValues.name,
//     path: formValues.path,
//     method: formValues.method,
//     description: formValues.description || '',
//     expected_status_code: formValues.expected_status_code,
//     requires_auth: formValues.requires_auth,
//     headers: formValues.headers || {}, // 👈 Objet vide si undefined
//     body: formValues.body || {}        // 👈 Objet vide si undefined
//   };

//   const request$ = this.selectedEndpointId
//     ? this.apiService.updateEndpoint(this.selectedEndpointId, payload)
//     : this.apiService.createEndpointForApi(this.apiId, payload);

//   request$.subscribe({
//     next: () => {
//       this.saving = false;
//       this.showForm = false;
//       this.loadEndpoints();
//     },
//     error: (err: any) => {
//       console.error('Détails erreur 400 Django:', err.error);
//       this.saving = false;
//     }
//   });
// }

submitForm(): void {
  if (this.endpointForm.invalid) return;

  this.saving = true;
  const formValues = this.endpointForm.value;

  // 1. Traitement du Body : On parse la chaîne en Objet JSON
  let formattedBody = {};

  if (formValues.body) {
    if (typeof formValues.body === 'string' && formValues.body.trim() !== '') {
      try {
        // On transforme la string du textarea en un vrai objet JSON JavaScript
        formattedBody = JSON.parse(formValues.body);
      } catch (error) {
        this.saving = false;
        alert('Le format du Body JSON est invalide. Veuillez vérifier la syntaxe (guillemets doubles, virgules...).');
        return;
      }
    } else if (typeof formValues.body === 'object') {
      formattedBody = formValues.body;
    }
  }

  // 2. Construction du payload propre
  const payload: Partial<Endpoint> = {
    name: formValues.name,
    path: formValues.path,
    method: formValues.method,
    description: formValues.description || '',
    expected_status_code: formValues.expected_status_code,
    requires_auth: formValues.requires_auth,
    headers: formValues.headers || {},
    body: formattedBody // 👈 Envoi d'un objet JSON propre à Django
  };

  const request$ = this.selectedEndpointId
    ? this.apiService.updateEndpoint(this.selectedEndpointId, payload)
    : this.apiService.createEndpointForApi(this.apiId, payload);

  request$.subscribe({
    next: () => {
      this.saving = false;
      this.showForm = false;
      this.loadEndpoints();
    },
    error: (err: any) => {
      console.error('Erreur lors de l\'enregistrement :', err);
      this.saving = false;
    }
  });
}

  deleteEndpoint(endpointId: number): void {
    if (!confirm('Supprimer cet endpoint ?')) return;

    // CORRECTION ICI: On ne passe que endpointId (1 seul argument)
    this.apiService.deleteEndpoint(endpointId).subscribe({
      next: () => this.loadEndpoints(),
      error: (err: unknown) => console.error(err)
    });
  }



  confirmDelete(endpointId: number): void {
    this.endpointToDeleteId = endpointId;
  }

  // 🗑️ Exécution de la suppression
  executeDelete(): void {
    if (!this.endpointToDeleteId) return;

    this.apiService.deleteEndpoint(this.endpointToDeleteId).subscribe({
      next: () => {
        this.endpointToDeleteId = undefined;
        this.loadEndpoints();
      },
      error: (err: unknown) => console.error(err)
    });
  }


}

  
