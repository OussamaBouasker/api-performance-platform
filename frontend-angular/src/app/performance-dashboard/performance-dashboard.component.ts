import { Component, OnInit, ElementRef, ViewChild, AfterViewInit } from '@angular/core';
import { Chart, registerables } from 'chart.js';
import { ApiService, PerformanceTimeline } from '../../app/core/services/api.service'; // Ajuste le chemin
Chart.register(...registerables);

@Component({
  selector: 'app-performance-dashboard',
  standalone: false,
  templateUrl: './performance-dashboard.component.html',
})
export class PerformanceDashboardComponent implements OnInit, AfterViewInit {
@ViewChild('timelineCanvas') private canvasRef!: ElementRef;
private chart: Chart | null = null;
  loading: boolean = true;
  errorMessage: string = '';

  constructor(private ApiService: ApiService) {}

  ngOnInit(): void {}

  ngAfterViewInit(): void {
    this.chargerDonneesReelles();
  }

  chargerDonneesReelles() {
    this.loading = true;
    this.ApiService.getPerformanceTimeline().subscribe({
      next: (data: PerformanceTimeline) => {
        this.loading = false;
        // Attendre que le DOM rafraîchisse le canvas si nécessaire
        setTimeout(() => this.dessinerGraphiqueTemporel(data), 50);
      },
      error: (err) => {
        this.loading = false;
        this.errorMessage = "Impossible de récupérer les données de performance du serveur.";
        console.error(err);
      }
    });
  }

  dessinerGraphiqueTemporel(data: PerformanceTimeline) {
    if (this.chart) {
      this.chart.destroy(); // Évite les superpositions de charts
    }

    // Nettoyer les labels pour n'afficher que l'heure (HH:MM:SS)
    const shortLabels = data.labels.map(l => l.split(' ')[1] || l);

    this.chart = new Chart(this.canvasRef.nativeElement, {
      type: 'line', // Graphique temporel par excellence
      data: {
        labels: shortLabels,
        datasets: [
          {
            label: 'Temps de réponse (ms)',
            data: data.response_times,
            borderColor: '#38bdf8',
            backgroundColor: 'rgba(56, 189, 248, 0.1)',
            borderWidth: 2,
            fill: true,
            tension: 0.3,
            yAxisID: 'y',
          },
          {
            label: 'Débit (req/sec)',
            data: data.requests_per_second,
            borderColor: '#34d399',
            backgroundColor: 'transparent',
            borderWidth: 2,
            borderDash: [5, 5], // Ligne pointillée pour différencier
            tension: 0.3,
            yAxisID: 'y1',
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: 'index',
          intersect: false,
        },
        scales: {
          x: {
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            ticks: { color: '#94a3b8', font: { family: 'monospace', size: 11 } }
          },
          y: {
            type: 'linear',
            position: 'left',
            title: { display: true, text: 'Latence (ms)', color: '#38bdf8' },
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            ticks: { color: '#94a3b8' }
          },
          y1: {
            type: 'linear',
            position: 'right',
            title: { display: true, text: 'Requêtes / sec', color: '#34d399' },
            grid: { drawOnChartArea: false },
            ticks: { color: '#94a3b8' }
          }
        },
        plugins: {
          legend: {
            labels: { color: '#f8fafc' }
          },
          tooltip: {
            backgroundColor: '#0f172a',
            titleColor: '#38bdf8',
            bodyColor: '#f8fafc',
            borderColor: '#334155',
            borderWidth: 1
          }
        }
      }
    });
  }
}