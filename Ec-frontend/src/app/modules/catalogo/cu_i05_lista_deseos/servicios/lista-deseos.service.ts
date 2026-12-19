import { HttpClient } from '@angular/common/http';
import { Injectable, computed, effect, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, catchError, map, of, tap, throwError } from 'rxjs';

import { TenantService } from '../../../../core/tenant/tenant.service';
import { LoginService } from '../../../autenticacion_seguridad/cu02_iniciar_sesion/servicios/login.service';
import { Deseo, ListaDeseos, ResultadoAlternar } from '../modelos/lista-deseos.model';

/**
 * CU-I05 · Lista de deseos del cliente en la tienda del portal. Única fuente de los corazones de inicio, catálogo,
 * búsqueda y detalle: los ids vienen del servidor (antes vivían en memoria y se perdían al recargar).
 */
@Injectable({ providedIn: 'root' })
export class ListaDeseosService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);
  private readonly login = inject(LoginService);
  private readonly tenant = inject(TenantService);
  private readonly baseUrl = '/api/v1/lista-deseos';

  /** Prendas guardadas (ids). Vacío para visitantes y empleados. */
  readonly ids = signal<ReadonlySet<number>>(new Set());
  readonly total = computed(() => this.ids().size);
  /** Clave «cliente@tienda» con la que se cargaron los ids: al cambiar, se recargan. */
  private cargadoPara: string | null = null;

  constructor() {
    // Cerrar sesión, entrar con otra cuenta o cambiar de tienda invalida la lista cargada.
    effect(() => {
      const clave = this.clave();
      if (clave !== this.cargadoPara) {
        this.ids.set(new Set());
        this.cargadoPara = null;
      }
    });
  }

  private esCliente(): boolean {
    return this.login.usuarioActual()?.rol?.toLowerCase() === 'cliente';
  }

  private clave(): string | null {
    const usuario = this.login.usuarioActual();
    const tienda = this.tenant.tenantActual()?.codigo ?? null;
    if (!usuario || !tienda || !this.esCliente()) return null;
    return `${usuario.id_usuario}@${tienda}`;
  }

  contiene(idProducto: number): boolean {
    return this.ids().has(idProducto);
  }

  /** Carga los ids una vez por cliente y tienda. Visitantes y empleados: nada. */
  asegurarCargada(): void {
    const clave = this.clave();
    if (!clave || clave === this.cargadoPara) return;
    this.cargadoPara = clave;
    this.http.get<number[]>(`${this.baseUrl}/ids`).subscribe({
      next: (ids) => this.ids.set(new Set(ids)),
      error: () => (this.cargadoPara = null),
    });
  }

  /**
   * Pulsar el corazón. El visitante va al login de la tienda (AC-7); el cambio se pinta al momento y se deshace si
   * el servidor lo rechaza.
   */
  alternar(idProducto: number, idTalla?: number | null): Observable<ResultadoAlternar> {
    if (!this.login.estaAutenticado()) {
      void this.router.navigate(this.tenant.ruta(['/login']));
      return of(null);
    }
    if (!this.esCliente()) {
      return throwError(() => new Error('La lista de deseos es para clientes de la tienda.'));
    }
    const estaba = this.contiene(idProducto);
    this.fijar(idProducto, !estaba);
    const peticion: Observable<unknown> = estaba
      ? this.http.delete<void>(`${this.baseUrl}/${idProducto}`)
      : this.http.put<Deseo>(`${this.baseUrl}/${idProducto}`, { id_talla: idTalla ?? null });
    return peticion.pipe(
      map((): ResultadoAlternar => (estaba ? 'quitado' : 'anadido')),
      catchError((e: unknown) => {
        this.fijar(idProducto, estaba);
        return throwError(() => e);
      }),
    );
  }

  lista(): Observable<ListaDeseos> {
    return this.http.get<ListaDeseos>(this.baseUrl).pipe(
      tap((l) => this.ids.set(new Set(l.items.map((i) => i.id_producto)))),
    );
  }

  quitar(idProducto: number): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/${idProducto}`).pipe(tap(() => this.fijar(idProducto, false)));
  }

  alertas(idProducto: number, alertas: boolean): Observable<Deseo> {
    return this.http.patch<Deseo>(`${this.baseUrl}/${idProducto}/alertas`, { alertas });
  }

  alertasTodas(alertas: boolean): Observable<{ alertas_activas: boolean }> {
    return this.http.patch<{ alertas_activas: boolean }>(`${this.baseUrl}/alertas`, { alertas });
  }

  private fijar(idProducto: number, presente: boolean): void {
    this.ids.update((actual) => {
      const nuevo = new Set(actual);
      if (presente) nuevo.add(idProducto);
      else nuevo.delete(idProducto);
      return nuevo;
    });
  }
}
