import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { PerfilCliente } from '../../../autenticacion_seguridad/cu04_gestionar_perfil/modelos/perfil.dto';
import { PerfilService } from '../../../autenticacion_seguridad/cu04_gestionar_perfil/servicios/perfil.service';
import { MisMedidasComponent } from './mis-medidas.component';

const PERFIL = {
  id_usuario: 7, numero_socio: '#0007', email: 'madame.perfil@fashionstore.com', rol: 'cliente',
  fecha_registro: '2026-01-01T00:00:00Z', miembro_desde: 'Enero 2026', nombres: 'Madame', apellidos: 'Perfil',
  acepta_marketing: true, altura_cm: null, busto_cm: 90, cintura_cm: 70, cadera_cm: 96,
  resumen_atelier: { visitas_registradas: 0, boutiques_visitadas: 0, preferencia_textil: '', estatus_membresia: '' },
} as PerfilCliente;

describe('MisMedidasComponent (CU-I02, AC-6)', () => {
  let servicio: {
    perfil: ReturnType<typeof signal<PerfilCliente | null>>;
    actualizarPerfil: ReturnType<typeof vi.fn>;
    borrarMedidas: ReturnType<typeof vi.fn>;
  };

  beforeEach(async () => {
    servicio = {
      perfil: signal<PerfilCliente | null>(PERFIL),
      actualizarPerfil: vi.fn((d) => of({ ...PERFIL, ...d })),
      borrarMedidas: vi.fn(() => of(undefined)),
    };
    await TestBed.configureTestingModule({
      imports: [MisMedidasComponent],
      providers: [{ provide: PerfilService, useValue: servicio }],
    }).compileComponents();
  });

  function crear() {
    const fixture = TestBed.createComponent(MisMedidasComponent);
    fixture.detectChanges();
    return { fixture, comp: fixture.componentInstance, dom: fixture.nativeElement as HTMLElement };
  }

  it('carga las medidas del perfil en el formulario', () => {
    const { comp } = crear();
    expect(comp['form'].getRawValue()).toEqual({ altura_cm: null, busto_cm: 90, cintura_cm: 70, cadera_cm: 96 });
  });

  it('guarda solo las medidas escritas', () => {
    const { comp } = crear();
    comp['form'].controls.altura_cm.setValue(165);
    comp['guardar']();
    expect(servicio.actualizarPerfil).toHaveBeenCalledWith({ altura_cm: 165, busto_cm: 90, cintura_cm: 70, cadera_cm: 96 });
    expect(comp['mensaje']()).toContain('Medidas guardadas');
  });

  it('rechaza valores fuera de rango sin llamar al backend', () => {
    const { comp } = crear();
    comp['form'].controls.busto_cm.setValue(300);
    comp['guardar']();
    expect(servicio.actualizarPerfil).not.toHaveBeenCalled();
    expect(comp['error']()).toContain('rango');
  });

  it('borra las medidas', () => {
    const { fixture, dom } = crear();
    (dom.querySelector('#btn-borrar-medidas') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(servicio.borrarMedidas).toHaveBeenCalled();
    expect(dom.textContent).toContain('Medidas borradas.');
  });

  it('sin medidas no ofrece borrarlas', () => {
    servicio.perfil.set({ ...PERFIL, busto_cm: null, cintura_cm: null, cadera_cm: null });
    const { dom } = crear();
    expect(dom.querySelector('#btn-borrar-medidas')).toBeNull();
  });

  it('muestra el error del backend', () => {
    servicio.actualizarPerfil.mockReturnValueOnce(throwError(() => new Error('Datos inválidos.')));
    const { comp } = crear();
    comp['guardar']();
    expect(comp['error']()).toBe('Datos inválidos.');
  });
});
