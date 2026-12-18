import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { COMPROBANTE_LITERAL, REPOSICION_LITERAL } from './reposicion.fixtures';
import { ReposicionService } from './reposicion.service';

describe('ReposicionService (CU-I04)', () => {
  let servicio: ReposicionService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    servicio = TestBed.inject(ReposicionService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('pide las sugerencias con ventana y objetivo', () => {
    let r: unknown;
    servicio.sugerencias(45, 21).subscribe((v) => (r = v));
    const req = http.expectOne((q) => q.url === '/api/v1/reposicion');
    expect(req.request.params.get('ventana')).toBe('45');
    expect(req.request.params.get('objetivo')).toBe('21');
    req.flush(REPOSICION_LITERAL);
    expect(r).toEqual(REPOSICION_LITERAL);
    expect(REPOSICION_LITERAL.reposicion[1].cobertura_dias).toBe('1.00'); // decimal como cadena
  });

  it('aprueba una transferencia', () => {
    const datos = { id_sucursal_origen: 3, id_sucursal_destino: 1, id_variante: 7, id_temporada: 1, cantidad: 10 };
    let r: unknown;
    servicio.aprobar(datos).subscribe((v) => (r = v));
    const req = http.expectOne('/api/v1/reposicion/transferencias');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(datos);
    req.flush(COMPROBANTE_LITERAL);
    expect(r).toEqual(COMPROBANTE_LITERAL);
  });

  it('descarga el CSV como blob', () => {
    servicio.csv(30, 14).subscribe();
    const req = http.expectOne((q) => q.url === '/api/v1/reposicion/csv');
    expect(req.request.responseType).toBe('blob');
    req.flush(new Blob(['sucursal,sku']));
  });
});
