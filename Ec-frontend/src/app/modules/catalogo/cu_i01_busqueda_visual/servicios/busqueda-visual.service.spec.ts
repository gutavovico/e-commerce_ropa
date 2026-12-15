import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { chipsDeAtributos, textoParaBuscar, textoValor } from '../modelos/busqueda-visual.model';
import { BusquedaVisualService, mensajeDeError } from './busqueda-visual.service';
import { INDICE_LITERAL, RESPUESTA_BUSQUEDA_LITERAL } from './busqueda-visual.fixtures';

describe('BusquedaVisualService (CU-I01)', () => {
  let servicio: BusquedaVisualService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    servicio = TestBed.inject(BusquedaVisualService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('envía la foto como multipart con canal web y devuelve el payload del backend', () => {
    let recibido: unknown;
    servicio.buscar(new Blob(['x'], { type: 'image/jpeg' }), 'foto.jpg').subscribe((r) => (recibido = r));

    const req = http.expectOne('/api/v1/busqueda-visual');
    expect(req.request.method).toBe('POST');
    const cuerpo = req.request.body as FormData;
    expect(cuerpo.get('canal')).toBe('web');
    expect((cuerpo.get('foto') as File).name).toBe('foto.jpg');
    req.flush(RESPUESTA_BUSQUEDA_LITERAL);

    expect(recibido).toEqual(RESPUESTA_BUSQUEDA_LITERAL);
    expect(RESPUESTA_BUSQUEDA_LITERAL.resultados[0].precio).toBe('240.00'); // importe como cadena
  });

  it('consulta el estado', () => {
    servicio.estado().subscribe();
    http.expectOne('/api/v1/busqueda-visual/estado').flush({ disponible: false, motivo: 'PLAN' });
  });

  it('lista el índice filtrado por estado', () => {
    let lista: unknown;
    servicio.listarIndice('fallido').subscribe((r) => (lista = r));
    http.expectOne('/api/v1/busqueda-visual/indice?estado=fallido').flush(INDICE_LITERAL);
    expect(lista).toEqual(INDICE_LITERAL);
  });

  it('indexa un lote, opcionalmente con las fallidas', () => {
    servicio.indexar(true).subscribe();
    const req = http.expectOne('/api/v1/busqueda-visual/indice?incluir_fallidas=true');
    expect(req.request.method).toBe('POST');
    req.flush({ indexadas: 1, fallidas: [], pendientes_restantes: 0 });
  });

  it('corrige con PUT', () => {
    const atributos = INDICE_LITERAL[0].atributos!;
    servicio.corregir(13, atributos).subscribe();
    const req = http.expectOne('/api/v1/busqueda-visual/indice/13');
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual(atributos);
    req.flush(INDICE_LITERAL[0]);
  });
});

describe('Presentación de atributos (CU-I01)', () => {
  it('muestra los valores con tildes y sin guiones bajos', () => {
    expect(textoValor('pantalon')).toBe('pantalón');
    expect(textoValor('sin_manga')).toBe('sin manga');
    expect(textoValor('negro')).toBe('negro');
  });

  it('arma los chips en el orden del vocabulario', () => {
    expect(chipsDeAtributos(RESPUESTA_BUSQUEDA_LITERAL.atributos_reconocidos)).toEqual([
      'camiseta', 'negro', 'otro', 'corto', 'holgada', 'corta', 'redondo', 'algodón',
    ]);
  });

  it('AC-4: arma el texto de búsqueda con tipo, color y estampado útil', () => {
    expect(textoParaBuscar(RESPUESTA_BUSQUEDA_LITERAL.atributos_reconocidos)).toBe('camiseta negro');
    expect(
      textoParaBuscar({ ...RESPUESTA_BUSQUEDA_LITERAL.atributos_reconocidos, tipo_prenda: 'vestido', estampado: 'floral' }),
    ).toBe('vestido negro floral');
  });

  it('traduce errores del contrato a mensajes legibles', () => {
    const conDetalle = new HttpErrorResponse({ status: 429, error: { detail: 'Espera un minuto.', code: 'DEMASIADAS_BUSQUEDAS' } });
    expect(mensajeDeError(conDetalle)).toBe('Espera un minuto.');
    expect(mensajeDeError(new HttpErrorResponse({ status: 0 }))).toContain('conexión');
    expect(mensajeDeError(new Error('x'))).toContain('Inténtalo');
  });
});
