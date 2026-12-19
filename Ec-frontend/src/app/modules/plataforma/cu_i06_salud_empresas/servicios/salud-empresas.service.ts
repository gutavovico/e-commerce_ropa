import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { DetalleSalud, PanelSalud } from '../modelos/salud-empresas.model';

/** CU-I06 · Lectura del panel de salud (solo super administrador). */
@Injectable({ providedIn: 'root' })
export class SaludEmpresasService {
  private readonly http = inject(HttpClient);
  private readonly base = '/api/v1/plataforma/salud';

  panel(): Observable<PanelSalud> {
    return this.http.get<PanelSalud>(this.base);
  }

  detalle(idTenant: number): Observable<DetalleSalud> {
    return this.http.get<DetalleSalud>(`${this.base}/${idTenant}`);
  }
}
