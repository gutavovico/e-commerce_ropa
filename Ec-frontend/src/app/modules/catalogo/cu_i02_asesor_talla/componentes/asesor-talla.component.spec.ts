import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it } from 'vitest';

import { AsesorTalla } from '../modelos/asesor-talla.model';
import {
  ASESOR_CLIENTE_LITERAL,
  ASESOR_SIN_DATOS_LITERAL,
  ASESOR_VISITANTE_LITERAL,
} from '../servicios/asesor-talla.fixtures';
import { AsesorTallaService } from '../servicios/asesor-talla.service';
import { AsesorTallaComponent } from './asesor-talla.component';

describe('AsesorTallaComponent (CU-I02)', () => {
  let respuesta: () => Observable<AsesorTalla>;

  beforeEach(async () => {
    respuesta = () => of(ASESOR_CLIENTE_LITERAL);
    await TestBed.configureTestingModule({
      imports: [AsesorTallaComponent],
      providers: [provideRouter([]), { provide: AsesorTallaService, useValue: { recomendar: () => respuesta() } }],
    }).compileComponents();
  });

  function crear() {
    const fixture = TestBed.createComponent(AsesorTallaComponent);
    fixture.componentRef.setInput('idProducto', 1);
    const emitidas: number[] = [];
    const guias: boolean[] = [];
    fixture.componentInstance.elegirTalla.subscribe((t) => emitidas.push(t));
    fixture.componentInstance.hayGuia.subscribe((g) => guias.push(g));
    fixture.detectChanges();
    return { fixture, dom: fixture.nativeElement as HTMLElement, emitidas, guias };
  }

  it('AC-1: muestra talla, confianza y motivo', () => {
    const { dom, guias } = crear();
    expect(dom.querySelector('#btn-talla-recomendada')?.textContent?.trim()).toBe('38');
    expect(dom.textContent).toContain('confianza alta');
    expect(dom.textContent).toContain('Según tus medidas y la guía de tallas de Vestidos');
    expect(guias).toEqual([true]);
  });

  it('AC-5: pulsar la talla la emite para seleccionarla', () => {
    const { dom, emitidas } = crear();
    (dom.querySelector('#btn-talla-recomendada') as HTMLButtonElement).click();
    expect(emitidas).toEqual([8]);
  });

  it('AC-3: sin datos invita a completar las medidas en el perfil', () => {
    respuesta = () => of(ASESOR_SIN_DATOS_LITERAL);
    const { dom, guias } = crear();
    const enlace = dom.querySelector('#asesor-sin-datos a');
    expect(enlace?.textContent).toContain('Completa tus medidas');
    expect(enlace?.getAttribute('href')).toContain('/perfil');
    expect(guias).toEqual([false]);
  });

  it('AC-7: el visitante ve la invitación a iniciar sesión y puede abrir la guía', () => {
    respuesta = () => of(ASESOR_VISITANTE_LITERAL);
    const { fixture, dom } = crear();
    expect(dom.querySelector('#asesor-sin-sesion')).not.toBeNull();
    fixture.componentRef.setInput('guiaAbierta', true);
    fixture.detectChanges();
    expect(dom.textContent).toContain('Guía de tallas · Vestidos');
    expect(dom.textContent).toContain('86–91');
  });

  it('AC-8: con talla única no muestra nada', () => {
    respuesta = () => of({ recomendacion: null, sin_recomendacion: 'TALLA_UNICA', guia: null, calce: null });
    const { dom } = crear();
    expect(dom.textContent?.trim()).toBe('');
  });

  it('si el backend falla, el detalle sigue igual', () => {
    respuesta = () => throwError(() => new Error('x'));
    const { dom, guias } = crear();
    expect(dom.textContent?.trim()).toBe('');
    expect(guias).toEqual([false]);
  });
});
