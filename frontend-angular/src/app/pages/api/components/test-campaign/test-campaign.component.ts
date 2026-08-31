import { Component, Input, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ApiService } from '../../../../core/services/api.service';
import { TestingService, ResultatTest } from '../../../../core/services/testing.service';
import { Endpoint } from '../../../../core/models/api.model';
import { TestCampaign } from '../../../../core/models/testing.model';


import { ChartConfiguration, ChartType } from 'chart.js'; // 📊 Import Chart.js
@Component({
  selector: 'app-test-campaign',
  standalone: false,
  templateUrl: './test-campaign.component.html'
})
export class TestCampaignComponent implements OnInit {
  @Input({ required: true }) apiId!: number;

  campaignForm!: FormGroup;
  endpoints: Endpoint[] = [];
  campaigns: TestCampaign[] = [];
  historyList: ResultatTest[] = [];

  loadingEndpoints = false;
  loadingCampaigns = false;
  saving = false;
  starting = false;
  loadingHistory = false;
  
  showForm = false;
  selectedCampaignId?: number;
  testResult: any = null;
  errorMessage: string | null = null;

  constructor(
    private fb: FormBuilder,
    private apiService: ApiService,
    private testingService: TestingService
  ) {}

  ngOnInit(): void {
    this.initForm();
    this.loadApiEndpoints();
    this.loadCampaigns();
  }

  initForm(): void {
    this.campaignForm = this.fb.group({
      endpoint: ['', Validators.required],
      name: ['', Validators.required],
      test_type: ['LOAD', Validators.required],
      number_of_users: [10, [Validators.required, Validators.min(1)]],
      spawn_rate: [2, [Validators.required, Validators.min(1)]],
      duration: [60, [Validators.required, Validators.min(1)]]
    });
  }

  // 1. Charger les endpoints de l'API
  private loadApiEndpoints(): void {
    this.loadingEndpoints = true;
    this.apiService.getApiEndpoints(this.apiId).subscribe({
      next: (data) => {
        this.endpoints = data;
        this.loadingEndpoints = false;
      },
      error: (err) => {
        console.error(err);
        this.loadingEndpoints = false;
      }
    });
  }

  // 2. READ : Charger les campagnes de test
  loadCampaigns(): void {
    this.loadingCampaigns = true;
    this.testingService.getCampaigns().subscribe({
      next: (data) => {
        this.campaigns = data.filter(c => c.api === Number(this.apiId));
        this.loadingCampaigns = false;
      },
      error: (err) => {
        console.error(err);
        this.loadingCampaigns = false;
      }
    });
  }

  // Formulaire pour créer
  openCreateForm(): void {
    this.selectedCampaignId = undefined;
    this.initForm();
    this.showForm = true;
  }

  // Formulaire pour modifier (UPDATE)
  openEditForm(campaign: TestCampaign): void {
    this.selectedCampaignId = campaign.id;
    this.campaignForm.patchValue({
      endpoint: campaign.endpoint,
      name: campaign.name,
      test_type: campaign.test_type,
      number_of_users: campaign.number_of_users,
      spawn_rate: campaign.spawn_rate,
      duration: campaign.duration
    });
    this.showForm = true;
  }

  // 3. CREATE / UPDATE : Soumission
  saveCampaign(): void {
    if (this.campaignForm.invalid) return;

    this.saving = true;
    this.errorMessage = null;

    const payload: Partial<TestCampaign> = {
      api: Number(this.apiId),
      endpoint: Number(this.campaignForm.value.endpoint),
      name: this.campaignForm.value.name,
      test_type: this.campaignForm.value.test_type,
      number_of_users: Number(this.campaignForm.value.number_of_users),
      spawn_rate: Number(this.campaignForm.value.spawn_rate),
      duration: Number(this.campaignForm.value.duration)
    };

    const request$ = this.selectedCampaignId
      ? this.testingService.createCampaign({ ...payload, id: this.selectedCampaignId } as TestCampaign)
      : this.testingService.createCampaign(payload as TestCampaign);

    request$.subscribe({
      next: () => {
        this.saving = false;
        this.showForm = false;
        this.loadCampaigns();
      },
      error: (err) => {
        this.saving = false;
        this.errorMessage = err.error?.detail || 'Erreur lors de l\'enregistrement';
      }
    });
  }

  // 4. DELETE : Supprimer une campagne
  deleteCampaign(id: number): void {
    if (!confirm('Voulez-vous vraiment supprimer cette campagne de test ?')) return;

    this.testingService.deleteCampaign(id).subscribe({
      next: () => this.loadCampaigns(),
      error: (err) => console.error(err)
    });
  }

  // // 🚀 5. START : Lancer le test et charger automatiquement l'historique
  // startTest(campaignId: number): void {
  //   this.starting = true;
  //   this.testResult = null;
  //   this.errorMessage = null;

  //   this.testingService.startTest(campaignId).subscribe({
  //     next: (res: any) => {
  //       this.starting = false;
  //       this.testResult = res;
  //       this.loadCampaigns();
  //       this.loadHistory(campaignId); // Rafraîchit directement la liste des historiques
  //     },
  //     error: (err: any) => {
  //       this.starting = false;
  //       this.errorMessage = err.error?.detail || 'Erreur lors de l\'exécution du test Locust.';
  //     }
  //   });
  // }

// 🚀 5. START : Lancer le test et charger l'historique avec une relance pour l'IA
  startTest(campaignId: number): void {
    this.starting = true;
    this.testResult = null;
    this.errorMessage = null;

    this.testingService.startTest(campaignId).subscribe({
      next: (res: any) => {
        this.starting = false;
        this.testResult = res;
        this.loadCampaigns();
        this.loadHistory(campaignId); // 1er chargement immédiat

        // 🟢 2ème chargement après 3 secondes (laisse le temps à n8n / IA de finir d'écrire en BDD)
        setTimeout(() => {
          if (this.selectedCampaignId === campaignId) {
            this.loadHistory(campaignId);
          }
        }, 3000);
      },
      error: (err: any) => {
        this.starting = false;
        this.errorMessage = err.error?.detail || 'Erreur lors de l\'exécution du test Locust.';
      }
    });
  }

  // 📜 6. Charger l'historique d'une campagne
  loadHistory(campaignId: number): void {
    this.selectedCampaignId = campaignId;
    this.loadingHistory = true;

    this.testingService.getCampaignHistory(campaignId).subscribe({
      next: (data: ResultatTest[]) => {
        this.historyList = data;
        this.loadingHistory = false;
      },
      error: (err: any) => {
        console.error('Erreur chargement historique :', err);
        this.loadingHistory = false;
      }
    });
  }





formatAiText(text: string): string {
  if (!text) return '';

  // Remplace les blocs **Action :** ou * *Action :* par des sous-titres ou puces HTML propres
  let formatted = text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') // Convertit le bold
    .replace(/\* \*Action :\*/g, '<br><span class="badge bg-primary-subtle text-primary border border-primary-subtle px-2 py-1 me-1"><i class="bi bi-play-circle me-1"></i>Action</span>')
    .replace(/\* \*Impact :\*/g, '<br><span class="badge bg-success-subtle text-success border border-success-subtle px-2 py-1 me-1"><i class="bi bi-graph-up-arrow me-1"></i>Impact</span>')
    .replace(/\* \*Justification :\*/g, '<br><span class="badge bg-info-subtle text-info border border-info-subtle px-2 py-1 me-1"><i class="bi bi-info-circle me-1"></i>Justification</span>');

  return formatted;
}

cleanMarkdown(text: string): string {
  if (!text) return '';
  // Remplace les **titre** par du HTML <strong> ou supprime-les pour un affichage propre
  return text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
}










  
}