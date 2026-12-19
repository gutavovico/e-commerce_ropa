import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { TenantService } from '../../../../core/tenant/tenant.service';
import { LoginService } from '../../../autenticacion_seguridad/cu02_iniciar_sesion/servicios/login.service';
import { DESEO_LITERAL, LISTA_LITERAL } from './lista-deseos.fixtures';
import { ListaDeseosService } from './lista-deseos.service';

describe('ListaDeseosService (CU-I05)', () => {
  let servicio: ListaDeseosService;
  let http: HttpTestingController;
  const usuario = signal<{ id_usuario: number; rol: string } | null>({ id_usuario: 7, rol: 'cliente' });
  const tienda = signal<{ codigo: string } | null>({ codigo: 'fashionstore' });
  const navegar = vi.fn();

  beforeEach(() => {
    usuario.set({ id_usuario: 7, rol: 'cliente' });
    tienda.set({ codigo: 'fashionstore' });
    navegar.mockReset();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: LoginService, useValue: { usuarioActual: usuario, estaAutenticado: () => usuario() !== null } },
        { provide: TenantService, useValue: { tenantActual: tienda, ruta: (r: string[]) => ['/fashionstore', ...r] } },
        { provide: Router, useValue: { navigate: navegar } },
      ],
    });
    servicio = TestBed.inject(ListaDeseosService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('carga los ids una sola vez por cliente y tienda', () => {
    servicio.asegurarCargada();
    servicio.asegurarCargada();
    http.expectOne('/api/v1/lista-deseos/ids').flush([1, 4]);
    expect(servicio.contiene(4)).toBe(true);
    expect(servicio.total()).toBe(2);
  });

  it('un visitante no pide nada y al pulsar el corazón va al login de la tienda (AC-7)', () => {
    usuario.set(null);
    TestBed.tick();
    servicio.asegurarCargada();
    let r: unknown = 'sin respuesta';
    servicio.alternar(1).subscribe((v) => (r = v));
    expect(r).toBeNull();
    expect(navegar).toHaveBeenCalledWith(['/fashionstore', '/login']);
  });

  it('AC-1/AC-2: añade con la talla y quita, pintando al momento', () => {
    let r: unknown;
    servicio.alternar(1, 8).subscribe((v) => (r = v));
    expect(servicio.contiene(1)).toBe(true);
    const put = http.expectOne('/api/v1/lista-deseos/1');
    expect(put.request.method).toBe('PUT');
    expect(put.request.body).toEqual({ id_talla: 8 });
    put.flush(DESEO_LITERAL);
    expect(r).toBe('anadido');

    servicio.alternar(1).subscribe((v) => (r = v));
    expect(servicio.contiene(1)).toBe(false);
    http.expectOne({ method: 'DELETE', url: '/api/v1/lista-deseos/1' }).flush(null, { status: 204, statusText: 'No Content' });
    expect(r).toBe('quitado');
  });

  it('si el servidor rechaza, deshace el corazón', () => {
    let error: unknown;
    servicio.alternar(1).subscribe({ error: (e) => (error = e) });
    http.expectOne('/api/v1/lista-deseos/1').flush(
      { detail: 'No registrado.', code: 'CLIENTE_NO_REGISTRADO' },
      { status: 403, statusText: 'Forbidden' },
    );
    expect(servicio.contiene(1)).toBe(false);
    expect(error).toBeInstanceOf(HttpErrorResponse);
  });

  it('un empleado no puede usar la lista', () => {
    usuario.set({ id_usuario: 2, rol: 'administrador' });
    let error: unknown;
    servicio.alternar(1).subscribe({ error: (e: Error) => (error = e.message) });
    expect(error).toContain('clientes');
  });

  it('la lista reemplaza los ids; alertas por prenda y todas', () => {
    servicio.lista().subscribe();
    http.expectOne('/api/v1/lista-deseos').flush(LISTA_LITERAL);
    expect([...servicio.ids()]).toEqual([1, 4]);
    expect(LISTA_LITERAL.items[1].precio_actual).toBe('960.00'); // importe como cadena

    servicio.alertas(1, false).subscribe();
    const a = http.expectOne('/api/v1/lista-deseos/1/alertas');
    expect(a.request.body).toEqual({ alertas: false });
    a.flush({ ...DESEO_LITERAL, alertas: false });

    servicio.alertasTodas(true).subscribe();
    http.expectOne({ method: 'PATCH', url: '/api/v1/lista-deseos/alertas' }).flush({ alertas_activas: true });

    servicio.quitar(4).subscribe();
    http.expectOne({ method: 'DELETE', url: '/api/v1/lista-deseos/4' }).flush(null);
    expect(servicio.contiene(4)).toBe(false);
  });

  it('cambiar de cuenta vacía la lista cargada', () => {
    servicio.asegurarCargada();
    http.expectOne('/api/v1/lista-deseos/ids').flush([1]);
    usuario.set({ id_usuario: 9, rol: 'cliente' });
    TestBed.tick();
    expect(servicio.total()).toBe(0);
  });
});
