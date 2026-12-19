import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { PanelSalud } from '../../modelos/salud-empresas.model';
import { DETALLE_SALUD_LITERAL, PANEL_SALUD_LITERAL } from '../../servicios/salud-empresas.fixtures';
import { SaludEmpresasService } from '../../servicios/salud-empresas.service';
import { INTERVALO_REFRESCO_MS, SaludEmpresasComponent } from './salud-empresas.component';

describe('SaludEmpresasComponent (CU-I06)', () => {
  const servicio = { panel: vi.fn(), detalle: vi.fn() };
  let visibilidad: DocumentVisibilityState = 'visible';

  function crear() {
    TestBed.configureTestingModule({
      imports: [SaludEmpresasComponent],
      providers: [{ provide: SaludEmpresasService, useValue: servicio }],
    });
    const f = TestBed.createComponent(SaludEmpresasComponent);
    f.detectChanges();
    return f;
  }
  const el = (f: ReturnType<typeof crear>) => f.nativeElement as HTMLElement;

  beforeEach(() => {
    vi.useFakeTimers();
    visibilidad = 'visible';
    vi.spyOn(document, 'visibilityState', 'get').mockImplementation(() => visibilidad);
    servicio.panel.mockReset().mockReturnValue(of(PANEL_SALUD_LITERAL));
    servicio.detalle.mockReset().mockReturnValue(of(DETALLE_SALUD_LITERAL));
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it('AC-1/AC-3/AC-4: resumen real y empresas de peor a mejor con semáforo, motivos y «Subir de plan»', () => {
    const f = crear();
    expect(el(f).querySelector('#resumen-riesgo')?.textContent).toContain('1 en riesgo');
    expect(el(f).querySelector('#resumen-ingreso')?.textContent).toContain('0');
    const filas = el(f).querySelectorAll('.empresa-salud');
    expect(filas.length).toBe(2);
    expect(filas[0].textContent).toContain('Menshopping');
    expect(filas[0].querySelector('.semaforo')?.textContent).toContain('En riesgo');
    expect(filas[0].querySelector('.motivos')?.textContent).toContain('Sin ventas pagadas en los últimos 30 días');
    expect(filas[0].querySelector('.etiqueta-subir-plan')).not.toBeNull();
    expect(filas[1].querySelector('.etiqueta-subir-plan')).toBeNull();
    expect(el(f).querySelector('#salud-actualizado')?.textContent).toMatch(/Actualizado a las \d{2}:\d{2}/);
  });

  it('AC-5: al pulsar una empresa muestra señales, 8 semanas y uso del plan; al volver a pulsar se cierra', () => {
    const f = crear();
    const boton = el(f).querySelector('.empresa-salud button') as HTMLButtonElement;
    boton.click();
    f.detectChanges();
    expect(servicio.detalle).toHaveBeenCalledWith(367);
    expect(el(f).querySelectorAll('.barra-semana').length).toBe(8);
    const uso = el(f).querySelectorAll('.uso-plan');
    expect(uso[0].textContent).toContain('2 / 2');
    expect(uso[1].textContent).toContain('sin límite');
    expect(el(f).querySelector('.detalle-salud')?.textContent).toContain('hace 39 días');
    boton.click();
    f.detectChanges();
    expect(el(f).querySelector('.detalle-salud')).toBeNull();
  });

  it('AC-8: se refresca solo cada 60 s (también el detalle abierto) sin vaciar la vista', () => {
    const f = crear();
    (el(f).querySelector('.empresa-salud button') as HTMLButtonElement).click();
    f.detectChanges();
    const nuevo: PanelSalud = {
      ...PANEL_SALUD_LITERAL,
      resumen: { ...PANEL_SALUD_LITERAL.resumen, por_semaforo: { sana: 1, observacion: 0, riesgo: 1, baja: 0 } },
    };
    servicio.panel.mockReturnValue(of(nuevo));
    vi.advanceTimersByTime(INTERVALO_REFRESCO_MS - 1);
    expect(servicio.panel).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(1);
    f.detectChanges();
    expect(servicio.panel).toHaveBeenCalledTimes(2);
    expect(servicio.detalle).toHaveBeenCalledTimes(2);
    expect(el(f).querySelector('#resumen-sanas')?.textContent).toContain('1 sanas');
    expect(el(f).textContent).not.toContain('Cargando la salud');
  });

  it('AC-8: con la pestaña del navegador oculta no refresca; al volver a verla, refresca al momento', () => {
    crear();
    visibilidad = 'hidden';
    vi.advanceTimersByTime(INTERVALO_REFRESCO_MS * 3);
    expect(servicio.panel).toHaveBeenCalledTimes(1);
    visibilidad = 'visible';
    document.dispatchEvent(new Event('visibilitychange'));
    expect(servicio.panel).toHaveBeenCalledTimes(2);
  });

  it('AC-8: un fallo del refresco conserva los datos y lo avisa', () => {
    const f = crear();
    servicio.panel.mockReturnValue(throwError(() => new Error('red')));
    vi.advanceTimersByTime(INTERVALO_REFRESCO_MS);
    f.detectChanges();
    expect(el(f).querySelectorAll('.empresa-salud').length).toBe(2);
    expect(el(f).querySelector('#salud-fallo-refresco')).not.toBeNull();
  });

  it('se detiene al destruirse (al salir de la pestaña)', () => {
    const f = crear();
    f.destroy();
    vi.advanceTimersByTime(INTERVALO_REFRESCO_MS * 2);
    expect(servicio.panel).toHaveBeenCalledTimes(1);
  });

  it('primer fallo: mensaje de error; sin empresas: estado vacío', () => {
    servicio.panel.mockReturnValue(throwError(() => new Error('red')));
    const f = crear();
    expect(el(f).querySelector('[role="alert"]')?.textContent).toContain('No se pudo cargar');
    TestBed.resetTestingModule();
    servicio.panel.mockReturnValue(of({ ...PANEL_SALUD_LITERAL, empresas: [] }));
    const g = crear();
    expect(el(g).querySelector('#salud-vacia')).not.toBeNull();
  });
});
