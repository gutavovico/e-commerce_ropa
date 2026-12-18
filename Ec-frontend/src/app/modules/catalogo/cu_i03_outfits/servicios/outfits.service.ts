import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, concatMap, from, map, of, toArray } from 'rxjs';

import { CarritoService } from '../../../compras_pagos/cu11_gestionar_carrito/servicios/carrito.service';
import { CategoriaRol, Look, LookCurado, LookCuradoEntrada, RolOutfit } from '../modelos/outfits.model';

/** Resultado de añadir una prenda del look a la bolsa. */
export interface ResultadoPrendaBolsa {
  id_producto: number;
  nombre: string;
  ok: boolean;
  mensaje?: string;
}

/** El servicio de la bolsa relanza el `HttpErrorResponse`: el texto útil es el `detail` del backend. */
function mensajeBolsa(e: unknown): string {
  if (e instanceof HttpErrorResponse) {
    const detalle = (e.error as { detail?: unknown } | null)?.detail;
    if (typeof detalle === 'string' && detalle) return detalle;
    if (e.status === 0) return 'Sin conexión con la tienda.';
  }
  return 'No se pudo añadir a la bolsa.';
}

/** Cliente HTTP de CU-I03. La tienda viaja en `X-Tenant` vía `authInterceptor`. */
@Injectable({ providedIn: 'root' })
export class OutfitsService {
  private readonly http = inject(HttpClient);
  private readonly bolsa = inject(CarritoService);
  private readonly baseUrl = '/api/v1/outfits';

  looksDe(idProducto: number): Observable<{ looks: Look[] }> {
    return this.http.get<{ looks: Look[] }>(`${this.baseUrl}/productos/${idProducto}`);
  }

  /**
   * O7: añade cada prenda con la variante elegida, en orden, con la bolsa existente (CU11). Una prenda que falla no
   * detiene las demás; el resultado dice qué entró y qué no.
   */
  anadirLook(prendas: { id_producto: number; nombre: string; id_variante: number }[]): Observable<ResultadoPrendaBolsa[]> {
    return from(prendas).pipe(
      concatMap((p) =>
        this.bolsa.agregarItem({ id_variante: p.id_variante, cantidad: 1 }).pipe(
          map((): ResultadoPrendaBolsa => ({ id_producto: p.id_producto, nombre: p.nombre, ok: true })),
          catchError((e: unknown) =>
            of<ResultadoPrendaBolsa>({
              id_producto: p.id_producto,
              nombre: p.nombre,
              ok: false,
              mensaje: mensajeBolsa(e),
            }),
          ),
        ),
      ),
      toArray(),
    );
  }

  // --- Administración -----------------------------------------------------------------------------

  categorias(): Observable<CategoriaRol[]> {
    return this.http.get<CategoriaRol[]>(`${this.baseUrl}/admin/categorias`);
  }

  cambiarRol(idCategoria: number, rol: RolOutfit | null): Observable<CategoriaRol> {
    return this.http.put<CategoriaRol>(`${this.baseUrl}/admin/categorias/${idCategoria}/rol`, { rol_outfit: rol });
  }

  looksCurados(): Observable<LookCurado[]> {
    return this.http.get<LookCurado[]>(`${this.baseUrl}/admin/looks`);
  }

  guardarLook(datos: LookCuradoEntrada, idLook?: number): Observable<LookCurado> {
    return idLook
      ? this.http.put<LookCurado>(`${this.baseUrl}/admin/looks/${idLook}`, datos)
      : this.http.post<LookCurado>(`${this.baseUrl}/admin/looks`, datos);
  }

  borrarLook(idLook: number): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/admin/looks/${idLook}`);
  }
}
