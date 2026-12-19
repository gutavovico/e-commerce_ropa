import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';

import { DETALLE_SALUD_LITERAL, PANEL_SALUD_LITERAL } from './salud-empresas.fixtures';
import { SaludEmpresasService } from './salud-empresas.service';

describe('SaludEmpresasService (CU-I06)', () => {
  function crear() {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    return { s: TestBed.inject(SaludEmpresasService), http: TestBed.inject(HttpTestingController) };
  }

  it('lee el panel y el detalle con el payload literal; los importes siguen siendo cadenas', () => {
    const { s, http } = crear();
    let panel: unknown;
    s.panel().subscribe((p) => (panel = p));
    http.expectOne('/api/v1/plataforma/salud').flush(PANEL_SALUD_LITERAL);
    expect(panel).toEqual(PANEL_SALUD_LITERAL);
    expect(typeof PANEL_SALUD_LITERAL.resumen.ingreso_mensual_estimado).toBe('string');

    let det: unknown;
    s.detalle(367).subscribe((d) => (det = d));
    http.expectOne('/api/v1/plataforma/salud/367').flush(DETALLE_SALUD_LITERAL);
    expect(det).toEqual(DETALLE_SALUD_LITERAL);
    http.verify();
  });
});
