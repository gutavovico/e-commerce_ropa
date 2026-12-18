import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import {
  AprobarTransferencia,
  ComprobanteTransferencia,
  ResultadoReposicion,
} from '../modelos/reposicion.model';

/** Cliente HTTP de CU-I04 (panel: va con el token del empleado). */
@Injectable({ providedIn: 'root' })
export class ReposicionService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = '/api/v1/reposicion';

  private params(ventana: number, objetivo: number): HttpParams {
    return new HttpParams().set('ventana', ventana).set('objetivo', objetivo);
  }

  sugerencias(ventana: number, objetivo: number): Observable<ResultadoReposicion> {
    return this.http.get<ResultadoReposicion>(this.baseUrl, { params: this.params(ventana, objetivo) });
  }

  aprobar(datos: AprobarTransferencia): Observable<ComprobanteTransferencia> {
    return this.http.post<ComprobanteTransferencia>(`${this.baseUrl}/transferencias`, datos);
  }

  csv(ventana: number, objetivo: number): Observable<Blob> {
    return this.http.get(`${this.baseUrl}/csv`, { params: this.params(ventana, objetivo), responseType: 'blob' });
  }
}
