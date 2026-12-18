import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import {
  AsesorTalla,
  CalcePrenda,
  CategoriaAdmin,
  FilaGuiaEntrada,
  GuiaTallas,
  TallaAdmin,
} from '../modelos/asesor-talla.model';

/** Cliente HTTP de CU-I02. La tienda viaja en `X-Tenant` vía `authInterceptor`. */
@Injectable({ providedIn: 'root' })
export class AsesorTallaService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = '/api/v1/asesor-talla';

  recomendar(idProducto: number): Observable<AsesorTalla> {
    return this.http.get<AsesorTalla>(`${this.baseUrl}/productos/${idProducto}`);
  }

  listarGuias(): Observable<GuiaTallas[]> {
    return this.http.get<GuiaTallas[]>(`${this.baseUrl}/guias`);
  }

  guardarGuia(idCategoria: number, filas: FilaGuiaEntrada[]): Observable<GuiaTallas> {
    return this.http.put<GuiaTallas>(`${this.baseUrl}/guias/${idCategoria}`, { filas });
  }

  borrarGuia(idCategoria: number): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/guias/${idCategoria}`);
  }

  calce(): Observable<CalcePrenda[]> {
    return this.http.get<CalcePrenda[]>(`${this.baseUrl}/calce`);
  }

  /** Categorías de la empresa (CU23, administrador). */
  categorias(): Observable<CategoriaAdmin[]> {
    return this.http.get<CategoriaAdmin[]>('/api/v1/admin/categorias');
  }

  /** Catálogo global de tallas (CU23, administrador). */
  tallas(): Observable<TallaAdmin[]> {
    return this.http.get<TallaAdmin[]>('/api/v1/admin/tallas');
  }
}

/** Mensaje legible de un error del contrato (`detail` del backend; 422 de Pydantic como lista). */
export function mensajeErrorAsesor(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    const detalle = (error.error as { detail?: unknown } | null)?.detail;
    if (typeof detalle === 'string' && detalle) {
      return detalle;
    }
    if (Array.isArray(detalle) && detalle.length > 0) {
      const primero = detalle[0] as { msg?: string };
      if (primero?.msg) {
        return primero.msg.replace(/^Value error, /, '');
      }
    }
    if (error.status === 0) {
      return 'No hay conexión con el servidor.';
    }
  }
  return 'No se pudo completar la operación. Inténtalo de nuevo.';
}
