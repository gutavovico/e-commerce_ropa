import { HttpErrorResponse } from '@angular/common/http';
import { Location } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Router, RouterLink } from '@angular/router';

import { ImportePipe } from '../../../../core/tenant/moneda';
import { RutaPortalPipe } from '../../../../core/tenant/ruta-portal.pipe';
import { TenantService } from '../../../../core/tenant/tenant.service';
import { Deseo, ListaDeseos } from '../modelos/lista-deseos.model';
import { ListaDeseosService } from '../servicios/lista-deseos.service';

function mensaje(e: unknown): string {
  if (e instanceof HttpErrorResponse) {
    const d = (e.error as { detail?: unknown } | null)?.detail;
    if (typeof d === 'string' && d) return d;
    if (e.status === 0) return 'Sin conexión con la tienda.';
  }
  return 'No se pudo completar la operación.';
}

/** CU-I05 · «Mi lista de deseos» (hoja del portal, con su propio «← Volver»). */
@Component({
  selector: 'app-lista-deseos',
  standalone: true,
  imports: [RouterLink, ImportePipe, RutaPortalPipe],
  templateUrl: './lista-deseos.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ListaDeseosComponent implements OnInit {
  private readonly servicio = inject(ListaDeseosService);
  private readonly location = inject(Location);
  private readonly destroyRef = inject(DestroyRef);
  private readonly router = inject(Router);
  private readonly tenant = inject(TenantService);

  protected readonly lista = signal<ListaDeseos | null>(null);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.servicio
      .lista()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (l) => {
          this.lista.set(l);
          this.cargando.set(false);
        },
        error: (e: unknown) => {
          this.error.set(mensaje(e));
          this.cargando.set(false);
        },
      });
  }

  /** Toda la tarjeta abre el detalle de la prenda (los enlaces internos ya navegan por sí solos). */
  protected abrir(d: Deseo): void {
    void this.router.navigate(this.tenant.ruta(['/productos', d.id_producto]));
  }

  protected volver(): void {
    this.location.back();
  }

  /** Bajó respecto al precio con que la guardó (comparación de cadenas decimales, sin aritmética de importes). */
  protected bajo(d: Deseo): boolean {
    return Number(d.precio_actual) < Number(d.precio_referencia);
  }

  protected quitar(d: Deseo): void {
    this.servicio
      .quitar(d.id_producto)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => this.lista.update((l) => (l ? { ...l, items: l.items.filter((i) => i.id_producto !== d.id_producto) } : l)),
        error: (e: unknown) => this.error.set(mensaje(e)),
      });
  }

  protected cambiarAlertas(d: Deseo, evento: Event): void {
    const activar = (evento.target as HTMLInputElement).checked;
    this.servicio
      .alertas(d.id_producto, activar)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (nuevo) =>
          this.lista.update((l) =>
            l
              ? {
                  alertas_activas: l.items.some((i) => (i.id_producto === nuevo.id_producto ? nuevo.alertas : i.alertas)),
                  items: l.items.map((i) => (i.id_producto === nuevo.id_producto ? nuevo : i)),
                }
              : l,
          ),
        error: (e: unknown) => this.error.set(mensaje(e)),
      });
  }

  protected cambiarTodas(evento: Event): void {
    const activar = (evento.target as HTMLInputElement).checked;
    this.servicio
      .alertasTodas(activar)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (r) =>
          this.lista.update((l) =>
            l ? { alertas_activas: r.alertas_activas, items: l.items.map((i) => ({ ...i, alertas: activar })) } : l,
          ),
        error: (e: unknown) => this.error.set(mensaje(e)),
      });
  }
}
