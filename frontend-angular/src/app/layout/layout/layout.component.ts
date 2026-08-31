import {
  AfterViewInit,
  Component,
  OnDestroy,
  Renderer2
} from '@angular/core';

@Component({
  selector: 'app-layout',
  standalone: false,
  templateUrl: './layout.component.html',
  styleUrl: './layout.component.css'
})
export class LayoutComponent implements AfterViewInit, OnDestroy {

  isSidebarCollapsed = false;

  toggleSidebar(): void {
    this.isSidebarCollapsed = !this.isSidebarCollapsed;
  }

  private templateScript?: HTMLScriptElement;

  constructor(private renderer: Renderer2) {}

  ngAfterViewInit(): void {
    /*
     * On attend que Angular termine complètement
     * l’affichage du navbar et du sidebar.
     */
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        this.loadTemplateScript();
      });
    });
  }

  private loadTemplateScript(): void {
    const oldScript = document.querySelector(
      'script[data-admin-template]'
    );

    if (oldScript) {
      oldScript.remove();
    }

    const script = this.renderer.createElement(
      'script'
    ) as HTMLScriptElement;

    /*
     * Le paramètre ajouté à la fin force le navigateur
     * à réexécuter le fichier.
     */
    script.src = `assets/js/main.js?v=${Date.now()}`;
    script.type = 'text/javascript';
    script.setAttribute(
      'data-admin-template',
      'true'
    );

    script.onload = () => {
      console.log(
        'Template main.js chargé après le layout'
      );
    };

    script.onerror = () => {
      console.error(
        'Impossible de charger assets/js/main.js'
      );
    };

    this.renderer.appendChild(
      document.body,
      script
    );

    this.templateScript = script;
  }

  ngOnDestroy(): void {
    if (this.templateScript) {
      this.templateScript.remove();
    }
  }
}