import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule, ViewportScroller } from '@angular/common';
import { RouterLink } from '@angular/router';

import { MarcaTiendaComponent } from '../../core/tenant/marca-tienda.component';
import { RutaPortalPipe } from '../../core/tenant/ruta-portal.pipe';

/** Sucursal pública de la tienda (`GET /api/v1/sucursales`). */
export interface SucursalPublica {
  id_sucursal: number;
  ciudad_nombre: string;
  nombre: string;
  direccion: string;
  telefono: string | null;
  horario_apertura: string;
  horario_cierre: string;
}

/**
 * Portada pública del portal de cada tienda (P2-CU02).
 *
 * Pulido 1: antes era una maqueta con prendas de demostración, métricas de ajuste inventadas, un chat simulado y
 * cuatro «boutiques» en Madrid, París, Milán y Barcelona, iguales para todas las empresas. Ahora muestra la marca de
 * la tienda, sus sucursales reales y las funciones que la plataforma ofrece de verdad.
 */
@Component({
  selector: 'app-landing',
  standalone: true,
  imports: [MarcaTiendaComponent, RutaPortalPipe, CommonModule, RouterLink],
  templateUrl: './landing.component.html',
  styleUrls: ['./landing.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LandingPageComponent implements OnInit {
  private readonly scroller = inject(ViewportScroller);
  private readonly http = inject(HttpClient);

  protected readonly sucursales = signal<SucursalPublica[]>([]);
  protected readonly sucursalesCargadas = signal(false);

  protected readonly funciones = [
    { titulo: 'Catálogo y colecciones', texto: 'Consulta precios, tallas y existencias por sucursal.' },
    { titulo: 'Reserva para probar en tienda', texto: 'Aparta una prenda y pruébatela en la sucursal que elijas.' },
    { titulo: 'Vestidor virtual', texto: 'Pruébate las prendas con la cámara antes de comprar.' },
    { titulo: 'Asistente de estilo', texto: 'Pregunta por prendas, tallas y sucursales.' },
  ];

  ngOnInit(): void {
    this.http.get<SucursalPublica[]>('/api/v1/sucursales').subscribe({
      next: (s) => {
        this.sucursales.set(s ?? []);
        this.sucursalesCargadas.set(true);
      },
      error: () => this.sucursalesCargadas.set(true),
    });
  }

  public scrollToSection(sectionId: string): void {
    const element = document.getElementById(sectionId);
    if (element && typeof element.scrollIntoView === 'function') {
      element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } else {
      this.scroller.scrollToAnchor(sectionId);
    }
  }

  protected hora(h: string): string {
    return (h || '').slice(0, 5);
  }
}
