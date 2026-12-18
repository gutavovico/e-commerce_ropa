import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { textoRango } from '../modelos/asesor-talla.model';
import { ASESOR_CLIENTE_LITERAL, CALCE_LITERAL, GUIAS_LITERAL } from './asesor-talla.fixtures';
import { AsesorTallaService, mensajeErrorAsesor } from './asesor-talla.service';

describe('AsesorTallaService (CU-I02)', () => {
  let servicio: AsesorTallaService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    servicio = TestBed.inject(AsesorTallaService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('pide la recomendación de una prenda', () => {
    let r: unknown;
    servicio.recomendar(1).subscribe((v) => (r = v));
    http.expectOne('/api/v1/asesor-talla/productos/1').flush(ASESOR_CLIENTE_LITERAL);
    expect(r).toEqual(ASESOR_CLIENTE_LITERAL);
  });

  it('lista, guarda y borra guías', () => {
    servicio.listarGuias().subscribe();
    http.expectOne('/api/v1/asesor-talla/guias').flush(GUIAS_LITERAL);

    const filas = [{ id_talla: 7, busto_min: 80, busto_max: 85, cintura_min: null, cintura_max: null, cadera_min: null, cadera_max: null }];
    servicio.guardarGuia(3, filas).subscribe();
    const put = http.expectOne('/api/v1/asesor-talla/guias/3');
    expect(put.request.method).toBe('PUT');
    expect(put.request.body).toEqual({ filas });
    put.flush(GUIAS_LITERAL[0]);

    servicio.borrarGuia(3).subscribe();
    const del = http.expectOne('/api/v1/asesor-talla/guias/3');
    expect(del.request.method).toBe('DELETE');
    del.flush(null);
  });

  it('pide el informe de calce y los catálogos de CU23', () => {
    servicio.calce().subscribe();
    http.expectOne('/api/v1/asesor-talla/calce').flush(CALCE_LITERAL);
    servicio.categorias().subscribe();
    http.expectOne('/api/v1/admin/categorias').flush([]);
    servicio.tallas().subscribe();
    http.expectOne('/api/v1/admin/tallas').flush([]);
  });

  it('traduce errores: detail de texto y lista de Pydantic', () => {
    expect(mensajeErrorAsesor(new HttpErrorResponse({ status: 422, error: { detail: 'Los rangos se solapan.' } })))
      .toBe('Los rangos se solapan.');
    expect(mensajeErrorAsesor(new HttpErrorResponse({
      status: 422, error: { detail: [{ msg: 'Value error, El rango de busto necesita mínimo y máximo.' }] },
    }))).toBe('El rango de busto necesita mínimo y máximo.');
  });

  it('formatea un rango de la guía', () => {
    expect(textoRango([80, 85])).toBe('80–85');
    expect(textoRango(null)).toBe('—');
  });
});
