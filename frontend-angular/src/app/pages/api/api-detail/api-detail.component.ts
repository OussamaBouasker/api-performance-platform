import { Component, OnInit } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { ApiService } from '../../../core/services/api.service';
import { Api } from '../../../core/models/api.model';

@Component({
  selector: 'app-api-detail',
  standalone: false,
  templateUrl: './api-detail.component.html'
})
export class ApiDetailComponent implements OnInit {
  api?: Api;
  step: number = 1;

  constructor(
    private route: ActivatedRoute,
    private apiService: ApiService
  ) {}

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    if (id) {
      this.apiService.getApi(id).subscribe({
        next: (data) => this.api = data,
        error: (err) => console.error(err)
      });
    }

    // Capture du paramètre d'URL pour ouvrir directement l'onglet souhaité
    this.route.queryParams.subscribe(params => {
      if (params['step']) {
        this.step = Number(params['step']);
      }
    });
  }
}