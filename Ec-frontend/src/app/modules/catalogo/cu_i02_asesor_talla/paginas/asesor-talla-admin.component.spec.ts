import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { CALCE_LITERAL, GUIAS_LITERAL } from '../servicios/asesor-talla.fixtures';
import { AsesorTallaService } from '../servicios/asesor-talla.service';
import { AsesorTallaAdminComponent } from './asesor-talla-admin.component';

const CATEGORIAS = [{ id_categoria: 3, nombre: 'Vestidos' }, { id_categoria: 6, nombre: 'Faldas' }];
const TALLAS = [{ id_talla: 8, codigo: '38', orden: 11 }, { id_talla: 7, codigo: '36', orden: 10 }];

describe('AsesorTallaAdminComponent (CU-I02, AC-9/AC-10)', () => {
  const servicio = {
    categorias: () => of(CATEGORIAS),
    tallas: () => of(TALLAS),
    listarGuias: () => of(GUIAS_LITERAL),
    calce: () => of(CALCE_LITERAL),
    guardarGuia: vi.fn((id: number) => of({ id_categoria: id, categoria: 'Faldas', filas: [] })),
    borrarGuia: vi.fn(() => of(undefined)),
  };

  beforeEach(async () => {
    vi.clearAllMocks();
    await TestBed.configureTestingModule({
      imports: [AsesorTallaAdminComponent],
      providers: [provideRouter([]), { provide: AsesorTallaService, useValue: servicio }],
    }).compileComponents();
  });

  function crear() {
    const fixture = TestBed.createComponent(AsesorTallaAdminComponent);
    fixture.detectChanges();
    return { fixture, comp: fixture.componentInstance, dom: fixture.nativeElement as HTMLElement };
  }

  it('lista categorías con y sin guía, y el informe de calce', () => {
    const { dom } = crear();
    const texto = (dom.textContent ?? '').replace(/\s+/g, ' ');
    expect(texto).toContain('Vestidos');
    expect(texto).toContain('36 · 38 · 40');
    expect(texto).toContain('Sin guía');
    expect(texto).toContain('Top lencero en lino y seda Milano');
    expect(texto).toContain('Talla pequeño');
  });

  it('edita una guía existente con sus rangos y tallas ordenadas', () => {
    const { comp } = crear();
    comp['editar'](3);
    expect(comp['filas']().get(8)?.busto).toEqual({ min: 86, max: 91 });
    expect(comp['tallasOrdenadas']().map((t) => t.codigo)).toEqual(['36', '38']);
  });

  it('AC-9: crea una guía nueva y la envía con los rangos escritos', () => {
    const { comp } = crear();
    comp['editar'](6);
    comp['alternarTalla'](7);
    comp['cambiar'](7, 'busto', 'min', { target: { value: '80' } } as unknown as Event);
    comp['cambiar'](7, 'busto', 'max', { target: { value: '85' } } as unknown as Event);
    comp['guardar']();
    expect(servicio.guardarGuia).toHaveBeenCalledWith(6, [{
      id_talla: 7, busto_min: 80, busto_max: 85, cintura_min: null, cintura_max: null, cadera_min: null, cadera_max: null,
    }]);
    expect(comp['mensaje']()).toContain('guardada');
    expect(comp['categoriaEditada']()).toBeNull();
  });

  it('no envía una guía vacía', () => {
    const { comp } = crear();
    comp['editar'](6);
    comp['guardar']();
    expect(servicio.guardarGuia).not.toHaveBeenCalled();
    expect(comp['error']()).toContain('al menos una talla');
  });

  it('muestra el error de solape del backend', () => {
    servicio.guardarGuia.mockReturnValueOnce(throwError(() => new HttpErrorResponse({
      status: 422, error: { detail: 'Los rangos de busto de las tallas 36 y 38 se solapan.' },
    })));
    const { comp } = crear();
    comp['editar'](3);
    comp['guardar']();
    expect(comp['error']()).toBe('Los rangos de busto de las tallas 36 y 38 se solapan.');
  });

  it('borra una guía', () => {
    const { comp } = crear();
    comp['borrar'](3);
    expect(servicio.borrarGuia).toHaveBeenCalledWith(3);
    expect(comp['guiaDe'](3)).toBeUndefined();
  });
});
