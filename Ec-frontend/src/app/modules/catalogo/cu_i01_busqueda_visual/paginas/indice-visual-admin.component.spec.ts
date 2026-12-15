import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { Indexacion, PrendaIndice } from '../modelos/busqueda-visual.model';
import { INDICE_LITERAL } from '../servicios/busqueda-visual.fixtures';
import { BusquedaVisualService } from '../servicios/busqueda-visual.service';
import { IndiceVisualAdminComponent } from './indice-visual-admin.component';

const PENDIENTE: PrendaIndice = { ...INDICE_LITERAL[1], id_producto: 22, estado: 'pendiente', origen: null, motivo_fallo: null };

describe('IndiceVisualAdminComponent (CU-I01, AC-11/AC-13)', () => {
  let lotes: Indexacion[];
  const servicio = {
    listarIndice: vi.fn(() => of([...INDICE_LITERAL, PENDIENTE])),
    indexar: vi.fn((_f: boolean) => of(lotes.shift()!)),
    corregir: vi.fn((id: number) => of({ ...INDICE_LITERAL[1], id_producto: id, estado: 'indexado', origen: 'manual',
      motivo_fallo: null, atributos: { ...INDICE_LITERAL[0].atributos!, tipo_prenda: 'pantalon' } } as PrendaIndice)),
  };

  beforeEach(async () => {
    vi.clearAllMocks();
    await TestBed.configureTestingModule({
      imports: [IndiceVisualAdminComponent],
      providers: [provideRouter([]), { provide: BusquedaVisualService, useValue: servicio }],
    }).compileComponents();
  });

  function crear() {
    const fixture = TestBed.createComponent(IndiceVisualAdminComponent);
    fixture.detectChanges();
    return { fixture, comp: fixture.componentInstance, dom: fixture.nativeElement as HTMLElement };
  }

  it('lista las prendas con su estado y cuenta por estado', () => {
    const { comp, dom } = crear();
    expect(comp['conteo']()).toEqual({ pendiente: 1, indexado: 1, fallido: 1 });
    const texto = dom.textContent ?? '';
    expect(texto).toContain('Top lencero en lino y seda Milano');
    expect(texto).toContain('camiseta · negro');
    expect(texto).toContain('La imagen no muestra una prenda reconocible.');
  });

  it('filtra por estado', () => {
    const { comp } = crear();
    comp['filtro'].set('fallido');
    expect(comp['visibles']().map((p) => p.id_producto)).toEqual([14]);
  });

  it('AC-11: indexa por lotes mientras bajen los pendientes y recarga al terminar', () => {
    lotes = [
      { indexadas: 10, fallidas: [], pendientes_restantes: 11 },
      { indexadas: 9, fallidas: [{ id_producto: 14, motivo: 'Sin prenda' }], pendientes_restantes: 1 },
      { indexadas: 1, fallidas: [], pendientes_restantes: 0 },
    ];
    const { comp } = crear();
    comp['indexar']();
    expect(servicio.indexar).toHaveBeenCalledTimes(3);
    expect(comp['progreso']()).toBe('20 indexadas · 0 pendientes');
    expect(comp['fallosLote']()).toEqual([{ id_producto: 14, motivo: 'Sin prenda' }]);
    expect(comp['indexando']()).toBe(false);
    expect(servicio.listarIndice).toHaveBeenCalledTimes(2);
  });

  it('AC-11: si un lote no reduce los pendientes (IA caída), se detiene', () => {
    lotes = [
      { indexadas: 0, fallidas: [{ id_producto: 1, motivo: 'El servicio de IA no respondió; se reintentará.' }], pendientes_restantes: 21 },
      { indexadas: 0, fallidas: [{ id_producto: 1, motivo: 'otra vez' }], pendientes_restantes: 21 },
    ];
    const { comp } = crear();
    comp['indexar']();
    expect(servicio.indexar).toHaveBeenCalledTimes(2);
    expect(comp['indexando']()).toBe(false);
  });

  it('muestra el error del backend al indexar', () => {
    servicio.indexar.mockReturnValueOnce(
      throwError(() => new HttpErrorResponse({ status: 503, error: { detail: 'Configura la clave de IA para indexar el catálogo.' } })),
    );
    const { comp } = crear();
    comp['indexar']();
    expect(comp['error']()).toBe('Configura la clave de IA para indexar el catálogo.');
  });

  it('AC-13: corrige los atributos con el vocabulario y reemplaza la fila', () => {
    const { fixture, comp, dom } = crear();
    comp['editar'](INDICE_LITERAL[1]);
    fixture.detectChanges();
    const tipo = dom.querySelector('select') as HTMLSelectElement;
    tipo.value = 'pantalon';
    tipo.dispatchEvent(new Event('change'));
    comp['guardar']();

    expect(servicio.corregir).toHaveBeenCalledWith(14, expect.objectContaining({ tipo_prenda: 'pantalon' }));
    const fila = comp['prendas']().find((p) => p.id_producto === 14)!;
    expect(fila.estado).toBe('indexado');
    expect(fila.origen).toBe('manual');
    expect(comp['editando']()).toBeNull();
  });
});
