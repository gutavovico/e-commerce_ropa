import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { CarritoService } from '../../../compras_pagos/cu11_gestionar_carrito/servicios/carrito.service';
import { variantePorDefecto } from '../modelos/outfits.model';
import { LOOKS_CURADOS_LITERAL, LOOKS_LITERAL } from './outfits.fixtures';
import { OutfitsService, ResultadoPrendaBolsa } from './outfits.service';

describe('OutfitsService (CU-I03)', () => {
  let servicio: OutfitsService;
  let http: HttpTestingController;
  const bolsa = { agregarItem: vi.fn() };

  beforeEach(() => {
    bolsa.agregarItem.mockReset();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), { provide: CarritoService, useValue: bolsa }],
    });
    servicio = TestBed.inject(OutfitsService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('pide los looks de una prenda', () => {
    let r: unknown;
    servicio.looksDe(3).subscribe((v) => (r = v));
    http.expectOne('/api/v1/outfits/productos/3').flush(LOOKS_LITERAL);
    expect(r).toEqual(LOOKS_LITERAL);
    expect(LOOKS_LITERAL.looks[0].total).toBe('1470.00'); // importe como cadena
  });

  it('O7: añade cada prenda en orden y sigue aunque una falle', () => {
    bolsa.agregarItem
      .mockReturnValueOnce(of({}))
      .mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 409, error: { detail: 'Sin stock en esa talla.', code: 'STOCK_INSUFICIENTE' } })))
      .mockReturnValueOnce(of({}));
    let resultado: ResultadoPrendaBolsa[] = [];
    servicio
      .anadirLook([
        { id_producto: 3, nombre: 'Blusa', id_variante: 7 },
        { id_producto: 4, nombre: 'Pantalón', id_variante: 10 },
        { id_producto: 2, nombre: 'Blazer', id_variante: 5 },
      ])
      .subscribe((r) => (resultado = r));

    expect(bolsa.agregarItem.mock.calls.map((c) => c[0])).toEqual([
      { id_variante: 7, cantidad: 1 },
      { id_variante: 10, cantidad: 1 },
      { id_variante: 5, cantidad: 1 },
    ]);
    expect(resultado.map((r) => r.ok)).toEqual([true, false, true]);
    expect(resultado[1].mensaje).toBe('Sin stock en esa talla.');
  });

  it('administración: categorías, rol, looks', () => {
    servicio.categorias().subscribe();
    http.expectOne('/api/v1/outfits/admin/categorias').flush([]);
    servicio.cambiarRol(5, null).subscribe();
    const rol = http.expectOne('/api/v1/outfits/admin/categorias/5/rol');
    expect(rol.request.body).toEqual({ rol_outfit: null });
    rol.flush({});
    servicio.looksCurados().subscribe();
    http.expectOne('/api/v1/outfits/admin/looks').flush(LOOKS_CURADOS_LITERAL);
    servicio.guardarLook({ nombre: 'X', activo: true, ids_producto: [3, 4] }).subscribe();
    expect(http.expectOne('/api/v1/outfits/admin/looks').request.method).toBe('POST');
    servicio.guardarLook({ nombre: 'X', activo: true, ids_producto: [3, 4] }, 2).subscribe();
    expect(http.expectOne('/api/v1/outfits/admin/looks/2').request.method).toBe('PUT');
    servicio.borrarLook(2).subscribe();
    expect(http.expectOne('/api/v1/outfits/admin/looks/2').request.method).toBe('DELETE');
  });
});

describe('variantePorDefecto (O7)', () => {
  it('elige la talla recomendada si está disponible', () => {
    expect(variantePorDefecto(LOOKS_LITERAL.looks[1].prendas[1])?.talla).toBe('M');
  });

  it('sin recomendación, la primera disponible', () => {
    expect(variantePorDefecto(LOOKS_LITERAL.looks[0].prendas[0])?.id_variante).toBe(8);
  });

  it('sin variantes disponibles, ninguna', () => {
    const prenda = { ...LOOKS_LITERAL.looks[0].prendas[0], variantes: [] };
    expect(variantePorDefecto(prenda)).toBeNull();
  });
});
