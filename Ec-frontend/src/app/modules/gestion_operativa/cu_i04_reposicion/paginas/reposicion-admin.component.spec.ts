import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { COMPROBANTE_LITERAL, DESTINO_LITERAL, REPOSICION_LITERAL, VACIO_LITERAL } from '../servicios/reposicion.fixtures';
import { ReposicionService } from '../servicios/reposicion.service';
import { ReposicionAdminComponent } from './reposicion-admin.component';

describe('ReposicionAdminComponent (CU-I04)', () => {
  const servicio = { sugerencias: vi.fn(), aprobar: vi.fn(), csv: vi.fn() };

  function crear() {
    TestBed.configureTestingModule({
      imports: [ReposicionAdminComponent],
      providers: [provideRouter([]), { provide: ReposicionService, useValue: servicio }],
    });
    const f = TestBed.createComponent(ReposicionAdminComponent);
    f.detectChanges();
    return f;
  }

  const texto = (f: ReturnType<typeof crear>) =>
    (f.nativeElement as HTMLElement).textContent!.replace(/\s+/g, ' ');

  beforeEach(() => {
    servicio.sugerencias.mockReset().mockReturnValue(of(REPOSICION_LITERAL));
    servicio.aprobar.mockReset();
    servicio.csv.mockReset();
  });

  it('AC-1/AC-2/AC-3: muestra reposición, «sin movimiento», predicción y transferencias', () => {
    const f = crear();
    expect(servicio.sugerencias).toHaveBeenCalledWith(30, 14);
    const t = texto(f);
    expect(f.nativeElement.querySelectorAll('.fila-reposicion').length).toBe(2);
    expect(t).toContain('Sin movimiento');
    expect(t).toContain('1 días');
    expect(t).toContain('25 uds (2027-01)');
    expect(t).toContain('Equipetrol');
    expect(t).toContain('Origen: 12 uds, mínimo 2');
  });

  it('AC-9: estados vacíos sin cifras inventadas', () => {
    servicio.sugerencias.mockReturnValue(of(VACIO_LITERAL));
    const f = crear();
    expect(f.nativeElement.querySelector('#vacio-reposicion')).not.toBeNull();
    expect(f.nativeElement.querySelector('#vacio-transferencias')).not.toBeNull();
    expect(f.nativeElement.querySelector('#btn-exportar').disabled).toBe(true);
  });

  it('AC-4: aprobar pide confirmación, envía la sugerencia y recalcula', () => {
    servicio.aprobar.mockReturnValue(of(COMPROBANTE_LITERAL));
    const f = crear();
    (f.nativeElement.querySelector('.btn-aprobar') as HTMLButtonElement).click();
    f.detectChanges();
    expect(servicio.aprobar).not.toHaveBeenCalled();
    (f.nativeElement.querySelector('.btn-confirmar') as HTMLButtonElement).click();
    f.detectChanges();
    expect(servicio.aprobar).toHaveBeenCalledWith({
      id_sucursal_origen: 3, id_sucursal_destino: 1, id_variante: 7, id_temporada: 1, cantidad: 10,
    });
    expect(servicio.sugerencias).toHaveBeenCalledTimes(2);
    expect(texto(f)).toContain('Transferidas 10 uds de BLU-SED-M-MAR de Equipetrol a Atelier Serrano');
  });

  it('AC-6: el encargado del destino ve la transferencia pero no puede aprobarla', () => {
    servicio.sugerencias.mockReturnValue(of(DESTINO_LITERAL));
    const f = crear();
    expect(f.nativeElement.querySelector('.btn-aprobar')).toBeNull();
    expect(f.nativeElement.querySelector('.aviso-origen').textContent).toContain('La aprueba Equipetrol');
  });

  it('AC-5: el 409 del backend se muestra tal cual', () => {
    servicio.aprobar.mockReturnValue(
      throwError(() => new HttpErrorResponse({
        status: 409,
        error: { detail: 'La sucursal de origen quedaria bajo su stock minimo.', code: 'ORIGEN_BAJO_MINIMO' },
      })),
    );
    const f = crear();
    (f.nativeElement.querySelector('.btn-aprobar') as HTMLButtonElement).click();
    f.detectChanges();
    (f.nativeElement.querySelector('.btn-confirmar') as HTMLButtonElement).click();
    f.detectChanges();
    expect(f.nativeElement.querySelector('[role="alert"]').textContent).toContain('bajo su stock minimo');
  });

  it('AC-7: cambiar ventana y objetivo (acotados al rango) y recalcular', () => {
    const f = crear();
    const ventana = f.nativeElement.querySelector('#ventana') as HTMLInputElement;
    ventana.value = '200';
    ventana.dispatchEvent(new Event('change'));
    const objetivo = f.nativeElement.querySelector('#objetivo') as HTMLInputElement;
    objetivo.value = '21';
    objetivo.dispatchEvent(new Event('change'));
    (f.nativeElement.querySelector('#btn-recalcular') as HTMLButtonElement).click();
    expect(servicio.sugerencias).toHaveBeenLastCalledWith(90, 21);
  });

  it('AC-7: exportar descarga el CSV', () => {
    servicio.csv.mockReturnValue(of(new Blob(['sucursal,sku'])));
    const crearUrl = vi.fn(() => 'blob:x');
    const revocar = vi.fn();
    Object.assign(URL, { createObjectURL: crearUrl, revokeObjectURL: revocar });
    const f = crear();
    (f.nativeElement.querySelector('#btn-exportar') as HTMLButtonElement).click();
    expect(servicio.csv).toHaveBeenCalledWith(30, 14);
    expect(crearUrl).toHaveBeenCalled();
    expect(revocar).toHaveBeenCalledWith('blob:x');
  });
});
