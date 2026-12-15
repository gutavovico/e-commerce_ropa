import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import {
  AtributosVisuales,
  BusquedaVisualRespuesta,
  EstadoBusquedaVisual,
  EstadoIndice,
  Indexacion,
  PrendaIndice,
} from '../modelos/busqueda-visual.model';

/** Cliente HTTP de CU-I01. La tienda viaja en `X-Tenant` vía `authInterceptor`. */
@Injectable({ providedIn: 'root' })
export class BusquedaVisualService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = '/api/v1/busqueda-visual';

  estado(): Observable<EstadoBusquedaVisual> {
    return this.http.get<EstadoBusquedaVisual>(`${this.baseUrl}/estado`);
  }

  buscar(foto: Blob, nombreArchivo: string): Observable<BusquedaVisualRespuesta> {
    const datos = new FormData();
    datos.append('foto', foto, nombreArchivo);
    datos.append('canal', 'web');
    return this.http.post<BusquedaVisualRespuesta>(this.baseUrl, datos);
  }

  listarIndice(estado?: EstadoIndice): Observable<PrendaIndice[]> {
    const params = estado ? new HttpParams().set('estado', estado) : undefined;
    return this.http.get<PrendaIndice[]>(`${this.baseUrl}/indice`, { params });
  }

  indexar(incluirFallidas = false): Observable<Indexacion> {
    const params = new HttpParams().set('incluir_fallidas', incluirFallidas);
    return this.http.post<Indexacion>(`${this.baseUrl}/indice`, null, { params });
  }

  corregir(idProducto: number, atributos: AtributosVisuales): Observable<PrendaIndice> {
    return this.http.put<PrendaIndice>(`${this.baseUrl}/indice/${idProducto}`, atributos);
  }
}

/** Mensaje legible para un error del contrato (422, 429, 502, 503, 403…). */
export function mensajeDeError(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    const detalle = (error.error as { detail?: unknown } | null)?.detail;
    if (typeof detalle === 'string' && detalle) {
      return detalle;
    }
    if (error.status === 0) {
      return 'No hay conexión con el servidor. Revisa tu red e inténtalo de nuevo.';
    }
    if (error.status === 413) {
      return 'La foto pesa demasiado. Usa una de hasta 5 MB.';
    }
  }
  return 'No pudimos completar la búsqueda por foto. Inténtalo de nuevo.';
}
