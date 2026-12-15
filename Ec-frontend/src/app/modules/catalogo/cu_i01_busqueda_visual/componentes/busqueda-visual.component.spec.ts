import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { BusquedaVisualRespuesta, EstadoBusquedaVisual } from '../modelos/busqueda-visual.model';
import { BusquedaVisualService } from '../servicios/busqueda-visual.service';
import { RESPUESTA_BUSQUEDA_LITERAL } from '../servicios/busqueda-visual.fixtures';
import { BusquedaVisualComponent } from './busqueda-visual.component';

function foto(tipo = 'image/jpeg', bytes = 10): File {
  return new File([new Uint8Array(bytes)], 'foto.jpg', { type: tipo });
}

describe('BusquedaVisualComponent (CU-I01)', () => {
  let estado: EstadoBusquedaVisual;
  let respuesta: () => Observable<BusquedaVisualRespuesta>;
  const servicio = {
    estado: () => of(estado),
    buscar: vi.fn((_f: Blob, _n: string) => respuesta()),
  };

  beforeEach(async () => {
    estado = { disponible: true, motivo: null };
    respuesta = () => of(RESPUESTA_BUSQUEDA_LITERAL);
    servicio.buscar.mockClear();
    await TestBed.configureTestingModule({
      imports: [BusquedaVisualComponent],
      providers: [provideRouter([]), { provide: BusquedaVisualService, useValue: servicio }],
    }).compileComponents();
  });

  function crear() {
    const fixture = TestBed.createComponent(BusquedaVisualComponent);
    fixture.detectChanges();
    return { fixture, comp: fixture.componentInstance, dom: fixture.nativeElement as HTMLElement };
  }

  it('AC-7: no muestra el botón si la tienda no tiene la búsqueda por foto', () => {
    estado = { disponible: false, motivo: 'PLAN' };
    const { dom } = crear();
    expect(dom.querySelector('#btn-busqueda-visual')).toBeNull();
  });

  it('muestra el botón y abre el panel', () => {
    const { fixture, dom } = crear();
    (dom.querySelector('#btn-busqueda-visual') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(dom.textContent).toContain('Elige o arrastra una foto');
  });

  it('AC-1/AC-2: busca y pinta atributos reconocidos y prendas con importe, parecido y stock', () => {
    const { fixture, comp, dom } = crear();
    comp['abierto'].set(true);
    comp['buscar'](foto());
    fixture.detectChanges();

    expect(servicio.buscar).toHaveBeenCalledTimes(1);
    const texto = dom.textContent ?? '';
    expect(texto).toContain('algodón');                         // chip legible
    expect(texto).toContain('Top lencero en lino y seda Milano');
    expect(texto).toContain('100% parecido');
    expect(texto).toContain('18 en tiendas');
    expect(texto).toMatch(/240[.,]00/);                          // importe formateado, sin €
    expect(texto).not.toContain('€');
    const enlaces = Array.from(dom.querySelectorAll('a')).map((a) => a.getAttribute('href'));
    expect(enlaces.some((h) => h?.endsWith('/productos/13'))).toBe(true);
  });

  it('AC-5: rechaza en el cliente un archivo que no es imagen o pesa más de 5 MB, sin llamar al backend', () => {
    const { comp } = crear();
    comp['buscar'](foto('application/pdf'));
    expect(comp['error']()).toContain('JPEG, PNG o WebP');
    comp['buscar'](foto('image/png', 5 * 1024 * 1024 + 1));
    expect(comp['error']()).toContain('5 MB');
    expect(servicio.buscar).not.toHaveBeenCalled();
  });

  it('AC-4: sin coincidencias ofrece buscar por texto y emite el texto sugerido', () => {
    respuesta = () => of({ ...RESPUESTA_BUSQUEDA_LITERAL, resultados: [] });
    const { fixture, comp, dom } = crear();
    const emitidos: string[] = [];
    comp.buscarTexto.subscribe((t) => emitidos.push(t));
    comp['abierto'].set(true);
    comp['buscar'](foto());
    fixture.detectChanges();

    expect(dom.textContent).toContain('No encontramos prendas parecidas');
    (dom.querySelector('#btn-buscar-texto-sugerido') as HTMLButtonElement).click();
    expect(emitidos).toEqual(['camiseta negro']);
    expect(comp['abierto']()).toBe(false);
  });

  it.each([
    [422, 'No reconocimos una prenda en la foto.'],
    [429, 'Has hecho demasiadas búsquedas por foto.'],
    [502, 'El servicio de reconocimiento de imágenes no respondió.'],
  ])('AC-3/6/10: muestra el detalle del error %s', (status, detalle) => {
    respuesta = () => throwError(() => new HttpErrorResponse({ status, error: { detail: detalle } }));
    const { fixture, comp, dom } = crear();
    comp['abierto'].set(true);
    comp['buscar'](foto());
    fixture.detectChanges();
    expect(dom.querySelector('[role="alert"]')?.textContent).toContain(detalle);
    expect(comp['buscando']()).toBe(false);
  });
});
