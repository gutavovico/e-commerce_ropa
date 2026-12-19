import { Location } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { TenantService } from '../../../../core/tenant/tenant.service';
import { DESEO_LITERAL, LISTA_LITERAL, LISTA_VACIA_LITERAL } from '../servicios/lista-deseos.fixtures';
import { ListaDeseosService } from '../servicios/lista-deseos.service';
import { ListaDeseosComponent } from './lista-deseos.component';

describe('ListaDeseosComponent (CU-I05)', () => {
  const servicio = { lista: vi.fn(), quitar: vi.fn(), alertas: vi.fn(), alertasTodas: vi.fn() };
  const atras = vi.fn();

  function crear() {
    TestBed.configureTestingModule({
      imports: [ListaDeseosComponent],
      providers: [
        provideRouter([]),
        { provide: ListaDeseosService, useValue: servicio },
        { provide: Location, useValue: { back: atras } },
        { provide: TenantService, useValue: { tenantActual: () => ({ codigo: 'fashionstore', moneda: 'BOB' }), ruta: (r: unknown[]) => ['/fashionstore', ...r] } },
      ],
    });
    const f = TestBed.createComponent(ListaDeseosComponent);
    f.detectChanges();
    return f;
  }
  const el = (f: ReturnType<typeof crear>) => f.nativeElement as HTMLElement;

  beforeEach(() => {
    servicio.lista.mockReset().mockReturnValue(of(LISTA_LITERAL));
    servicio.quitar.mockReset().mockReturnValue(of(undefined));
    servicio.alertas.mockReset();
    servicio.alertasTodas.mockReset();
    atras.mockReset();
  });

  it('AC-3: muestra precio actual, la bajada respecto al de referencia y el stock de la talla', () => {
    const f = crear();
    const filas = el(f).querySelectorAll('.deseo');
    expect(filas.length).toBe(2);
    expect(filas[0].textContent).toContain('Talla 38');
    expect(filas[0].textContent).toContain('Hay stock de tu talla');
    expect(filas[0].querySelector('.precio-antes')).toBeNull();
    expect(filas[1].textContent).toContain('Cualquier talla');
    expect(filas[1].textContent).toContain('Agotada: te avisaremos');
    expect(filas[1].querySelector('.precio-antes')).not.toBeNull();
    expect(filas[1].textContent).toContain('Bajó de precio');
  });

  it('pulsar la tarjeta abre el detalle de la prenda; los avisos y «Quitar» no navegan', () => {
    const f = crear();
    const nav = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const fila = el(f).querySelector('.deseo') as HTMLElement;
    (fila.querySelector('.btn-quitar') as HTMLElement).click();
    expect(nav).not.toHaveBeenCalled();
    fila.querySelector('p')!.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    expect(nav).toHaveBeenCalledWith(['/fashionstore', '/productos', LISTA_LITERAL.items[0].id_producto]);
  });

  it('AC-3: estado vacío sin números inventados', () => {
    servicio.lista.mockReturnValue(of(LISTA_VACIA_LITERAL));
    const f = crear();
    expect(el(f).querySelector('#lista-vacia')).not.toBeNull();
    expect(el(f).querySelector('#alertas-todas')).toBeNull();
  });

  it('AC-2: quitar saca la prenda de la lista', () => {
    const f = crear();
    (el(f).querySelector('.btn-quitar') as HTMLButtonElement).click();
    f.detectChanges();
    expect(servicio.quitar).toHaveBeenCalledWith(1);
    expect(el(f).querySelectorAll('.deseo').length).toBe(1);
  });

  it('AC-6: avisos por prenda y para todas', () => {
    servicio.alertas.mockReturnValue(of({ ...DESEO_LITERAL, alertas: false }));
    servicio.alertasTodas.mockReturnValue(of({ alertas_activas: true }));
    const f = crear();
    const casilla = el(f).querySelector('.alerta-prenda') as HTMLInputElement;
    casilla.checked = false;
    casilla.dispatchEvent(new Event('change'));
    f.detectChanges();
    expect(servicio.alertas).toHaveBeenCalledWith(1, false);
    const todas = el(f).querySelector('#alertas-todas') as HTMLInputElement;
    todas.checked = true;
    todas.dispatchEvent(new Event('change'));
    f.detectChanges();
    expect(servicio.alertasTodas).toHaveBeenCalledWith(true);
    expect([...el(f).querySelectorAll<HTMLInputElement>('.alerta-prenda')].every((c) => c.checked)).toBe(true);
  });

  it('muestra el error del backend y vuelve con Location.back()', () => {
    servicio.lista.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 403, error: { detail: 'No estás registrada en esta tienda.' } })),
    );
    const f = crear();
    expect(el(f).querySelector('[role="alert"]')?.textContent).toContain('No estás registrada');
    (el(f).querySelector('#btn-volver-lista') as HTMLButtonElement).click();
    expect(atras).toHaveBeenCalled();
  });
});
