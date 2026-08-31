import { Component, OnInit } from '@angular/core';
import { ApiService } from '../../../core/services/api.service';
import { Api } from '../../../core/models/api.model';

@Component({
  selector: 'app-api-list',
  standalone: false,
  templateUrl: './api-list.component.html'
})
export class ApiListComponent implements OnInit {
  apis: Api[] = [];
  filteredApis: Api[] = [];
  searchTerm = '';
  loading = false;

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    this.loadApis();
  }

  loadApis(): void {
    this.loading = true;
    this.apiService.getApis().subscribe({
      next: (data) => {
        this.apis = data;
        this.filteredApis = data;
        this.loading = false;
      },
      error: (err) => {
        console.error(err);
        this.loading = false;
      }
    });
  }

  filterApis(): void {
    const term = this.searchTerm.toLowerCase().trim();
    if (!term) {
      this.filteredApis = this.apis;
      return;
    }
    this.filteredApis = this.apis.filter(api => 
      api.name.toLowerCase().includes(term) || 
      api.base_url.toLowerCase().includes(term)
    );
  }

  deleteApi(id: number | undefined): void {
    if (!id) return;
    if (confirm('Voulez-vous vraiment supprimer cette API ?')) {
      this.apiService.deleteApi(id).subscribe({
        next: () => {
          this.apis = this.apis.filter(a => a.id !== id);
          this.filterApis();
        },
        error: (err) => console.error('Erreur de suppression', err)
      });
    }
  }

  getStatusBadgeClass(status: string): string {
    switch (status) {
      case 'ACTIVE': return 'text-bg-success';
      case 'TESTING': return 'text-bg-warning';
      case 'INACTIVE': return 'text-bg-secondary';
      default: return 'text-bg-light';
    }
  }

  selectedApiIdForDelete: number | null = null;
openDeleteModal(id: number): void {
    this.selectedApiIdForDelete = id;
  }

  // 2. Exécute la suppression après confirmation dans le modal
  confirmDelete(): void {
    if (this.selectedApiIdForDelete === null) return;

    this.apiService.deleteApi(this.selectedApiIdForDelete).subscribe({
      next: () => {
        this.apis = this.apis.filter(api => api.id !== this.selectedApiIdForDelete);
        this.selectedApiIdForDelete = null;
      },
      error: (err) => {
        console.error('Erreur lors de la suppression :', err);
      }
    });
  }
  
}