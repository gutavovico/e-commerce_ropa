import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { CATEGORIAS_LITERAL, LOOKS_CURADOS_LITERAL } from '../servicios/outfits.fixtures';
import { OutfitsService } from '../servicios/outfits.service';
import { OutfitsAdminComponent } from './outfits-admin.component';

const PRODUCTOS = [
  { id_producto: 3, nombre: 'Blusa de satén fluido', id_categoria: 1 },
  { id_producto: 2, nombre: 'Blazer estructurado en lana virgen', id_categoria: 4 },
  { id_producto: 9, nombre: 'Prenda de la Colección Atelier', id_categoria: 7 },
];

describe('OutfitsAdminComponent (CU-I03, AC-8/AC-9)', () => {
  let http: HttpTestingController;
  const servicio = {
    categorias: vi.fn(() => of(CATEGORIAS_LITERAL)),
    looksCurados: () => of(LOOKS_CURADOS_LITERAL),
    cambiarRol: vi.fn(() => of({})),
    guardarLook: vi.fn((d: { nombre: string }, _idLook?: number) => of({ id_look: 9, nombre: d.nombre, activo: true, prendas: [] })),
    borrarLook: vi.fn(() => of(undefined)),
  };

  beforeEach(async () => {
    vi.clearAllMocks();
    await TestBed.configureTestingModule({
      imports: [OutfitsAdminComponent],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting(),
        { provide: OutfitsService, useValue: servicio }],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function crear() {
    const fixture = TestBed.createComponent(OutfitsAdminComponent);
    fixture.detectChanges();
    http.expectOne((r) => r.url === '/api/v1/admin/productos').flush(PRODUCTOS);
    fixture.detectChanges();
    return { fixture, comp: fixture.componentInstance, dom: fixture.nativeElement as HTMLElement };
  }

  it('lista categorías con su rol y los looks de la tienda', () => {
    const { dom } = crear();
    const texto = (dom.textContent ?? '').replace(/\s+/g, ' ');
    expect(texto).toContain('Parte de arriba');
    expect(texto).toContain('No entra en looks'); // Colección Atelier sin rol
    expect(texto).toContain('Oficina elegante');
    expect(dom.querySelector('#aviso-sin-roles')).toBeNull();
  });

  it('AC-8: cambiar el rol de una categoría y recargar los roles efectivos', () => {
    const { comp } = crear();
    comp['cambiarRol'](CATEGORIAS_LITERAL[3], { target: { value: 'superior' } } as unknown as Event);
    expect(servicio.cambiarRol).toHaveBeenCalledWith(7, 'superior');
    expect(servicio.categorias).toHaveBeenCalledTimes(2);
  });

  it('el selector de prendas solo ofrece las que tienen rol', () => {
    const { comp } = crear();
    expect(comp['prendasConRol']().map((p) => p.id_producto)).toEqual([3, 2]);
  });

  it('AC-9: crea un look nuevo con las prendas elegidas', () => {
    const { comp } = crear();
    comp['nuevo']();
    comp['nombre'].set('Noche');
    comp['alternar'](3);
    comp['alternar'](2);
    comp['guardar']();
    expect(servicio.guardarLook).toHaveBeenCalledWith({ nombre: 'Noche', activo: true, ids_producto: [3, 2] }, undefined);
    expect(comp['mensaje']()).toContain('Noche');
  });

  it('AC-9: muestra el error del backend al guardar un look inválido', () => {
    servicio.guardarLook.mockReturnValueOnce(throwError(() => new HttpErrorResponse({
      status: 422, error: { detail: 'El look necesita una parte de arriba y una de abajo…', code: 'LOOK_INVALIDO' },
    })));
    const { comp } = crear();
    comp['editar'](LOOKS_CURADOS_LITERAL[0]);
    comp['guardar']();
    expect(comp['error']()).toContain('parte de arriba');
    expect(servicio.guardarLook.mock.calls[0][1]).toBe(2);
  });

  it('borra un look', () => {
    const { comp } = crear();
    comp['borrar'](LOOKS_CURADOS_LITERAL[0]);
    expect(servicio.borrarLook).toHaveBeenCalledWith(2);
    expect(comp['looks']()).toEqual([]);
  });
});
