import { computed, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { LoginService } from '../../../autenticacion_seguridad/cu02_iniciar_sesion/servicios/login.service';
import { LOOKS_LITERAL } from '../servicios/outfits.fixtures';
import { OutfitsService } from '../servicios/outfits.service';
import { CompletaElLookComponent } from './completa-el-look.component';

describe('CompletaElLookComponent (CU-I03)', () => {
  let looks = LOOKS_LITERAL;
  const sesion = signal<object | null>({ rol: 'cliente' });
  const servicio = {
    looksDe: vi.fn(() => of(looks)),
    anadirLook: vi.fn((prendas: { id_producto: number; nombre: string }[]) =>
      of(prendas.map((p, i) => ({ ...p, ok: i !== 1, mensaje: i === 1 ? 'Sin stock en esa talla.' : undefined }))),
    ),
  };

  beforeEach(async () => {
    looks = LOOKS_LITERAL;
    sesion.set({ rol: 'cliente' });
    vi.clearAllMocks();
    await TestBed.configureTestingModule({
      imports: [CompletaElLookComponent],
      providers: [
        provideRouter([]),
        { provide: OutfitsService, useValue: servicio },
        { provide: LoginService, useValue: { estaAutenticado: computed(() => sesion() !== null) } },
      ],
    }).compileComponents();
  });

  function crear() {
    const fixture = TestBed.createComponent(CompletaElLookComponent);
    fixture.componentRef.setInput('idProducto', 3);
    fixture.detectChanges();
    return { fixture, comp: fixture.componentInstance, dom: fixture.nativeElement as HTMLElement };
  }

  it('AC-1/AC-2: muestra los looks, el de la tienda primero, con total, roles y motivos', () => {
    const { dom } = crear();
    const texto = (dom.textContent ?? '').replace(/\s+/g, ' ');
    expect(texto).toContain('Propuesto por la tienda · Oficina elegante');
    expect(texto).toContain('Parte de arriba');
    expect(texto).toContain('Otros clientes las compraron juntas');
    expect(texto).toMatch(/Total del look: .*1\.470,00/);
    expect(texto).not.toContain('€');
  });

  it('AC-7: cada prenda enlaza a su detalle', () => {
    const { dom } = crear();
    const enlaces = Array.from(dom.querySelectorAll('a')).map((a) => a.getAttribute('href'));
    expect(enlaces.some((h) => h?.endsWith('/productos/18'))).toBe(true);
  });

  it('AC-4: sin looks no se muestra nada', () => {
    looks = { looks: [] };
    const { dom } = crear();
    expect(dom.querySelector('#completa-el-look')).toBeNull();
  });

  it('AC-6: el visitante debe iniciar sesión para añadir el look', () => {
    sesion.set(null);
    const { dom } = crear();
    expect(dom.querySelector('#btn-anadir-look-0')).toBeNull();
    expect(dom.textContent).toContain('Inicia sesión');
  });

  it('AC-5: preselecciona la talla del asesor y añade el look informando del resultado', () => {
    const { fixture, comp, dom } = crear();
    (dom.querySelector('#btn-anadir-look-1') as HTMLButtonElement).click();
    fixture.detectChanges();

    expect(comp['elecciones']()[18]).toBe(132); // la M recomendada
    expect(dom.textContent).toContain('M · Camel (tu talla)');

    (dom.querySelector('#btn-confirmar-look') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(servicio.anadirLook).toHaveBeenCalledWith([
      { id_producto: 3, nombre: 'Blusa de satén fluido', id_variante: 8 },
      { id_producto: 18, nombre: 'Falda asimétrica en satén de seda Lyon', id_variante: 132 },
      { id_producto: 2, nombre: 'Blazer estructurado en lana virgen', id_variante: 5 },
    ]);
    const texto = dom.textContent ?? '';
    expect(texto).toContain('2 de 3 prendas añadidas a la bolsa.');
    expect(texto).toContain('Sin stock en esa talla.');
  });

  it('se puede quitar una prenda del look antes de añadirlo', () => {
    const { fixture, comp, dom } = crear();
    (dom.querySelector('#btn-anadir-look-0') as HTMLButtonElement).click();
    fixture.detectChanges();
    comp['elegir'](2, { target: { value: '' } } as unknown as Event);
    comp['confirmar']();
    expect(servicio.anadirLook.mock.calls[0][0].map((p: { id_producto: number }) => p.id_producto)).toEqual([3, 4]);
  });
});
