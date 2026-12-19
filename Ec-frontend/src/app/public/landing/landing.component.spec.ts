import { entrarEnTienda } from '../../core/tenant/tenant.testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { ViewportScroller } from '@angular/common';
import { LandingPageComponent } from './landing.component';

/** Respuesta literal de `GET /api/v1/sucursales` de FASHION STORE en pruebas-multitenant (2026-12-19). */
const SUCURSALES_LITERAL = [
  {
    id_sucursal: 1, id_ciudad: 1, ciudad_nombre: 'Santa Cruz de la Sierra', nombre: 'Atelier Serrano - Madrid',
    direccion: 'Calle Serrano 48', telefono: '+34 91 555 1234', horario_apertura: '09:00', horario_cierre: '20:00',
  },
  {
    id_sucursal: 2, id_ciudad: 1, ciudad_nombre: 'Santa Cruz de la Sierra', nombre: 'Boutique Central - Santa Cruz',
    direccion: 'Av. San Martín 100', telefono: '+591 3 333 4444', horario_apertura: '09:00', horario_cierre: '20:00',
  },
];

describe('LandingPageComponent (pulido 1: sin datos inventados)', () => {
  let component: LandingPageComponent;
  let fixture: ComponentFixture<LandingPageComponent>;
  let http: HttpTestingController;
  const mockViewportScroller = { scrollToAnchor: vi.fn() };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [LandingPageComponent],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ViewportScroller, useValue: mockViewportScroller },
      ],
    }).compileComponents();
    entrarEnTienda(); // P2-CU02: dentro del portal de FASHION STORE

    fixture = TestBed.createComponent(LandingPageComponent);
    component = fixture.componentInstance;
    http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
  });

  const el = () => fixture.nativeElement as HTMLElement;

  it('muestra la marca de la tienda y los accesos de sesión', () => {
    expect(el().querySelector('header')?.textContent).toContain('FASHION STORE');
    expect(el().textContent).toContain('INICIAR SESIÓN');
    expect(el().textContent).toContain('REGISTRAR');
  });

  it('las sucursales salen del servidor, nunca de una lista escrita a mano', () => {
    http.expectOne('/api/v1/sucursales').flush(SUCURSALES_LITERAL);
    fixture.detectChanges();
    const tarjetas = el().querySelectorAll('.sucursal');
    expect(tarjetas.length).toBe(2);
    expect(tarjetas[1].textContent).toContain('Boutique Central - Santa Cruz');
    expect(tarjetas[1].textContent).toContain('09:00 – 20:00');
    expect(el().textContent).not.toContain('Montenapoleone');
    expect(el().textContent).not.toContain('Saint-Honoré');
  });

  it('sin sucursales, el estado vacío', () => {
    http.expectOne('/api/v1/sucursales').flush([]);
    fixture.detectChanges();
    expect(el().querySelector('#landing-sin-sucursales')).not.toBeNull();
  });

  it('no muestra métricas de ajuste ni fotos de stock inventadas', () => {
    http.expectOne('/api/v1/sucursales').flush([]);
    fixture.detectChanges();
    expect(el().textContent).not.toMatch(/98[.,]4 ?%|Biella|Lyon/);
    expect(el().innerHTML).not.toContain('unsplash');
  });

  it('scrollToSection usa scrollIntoView si existe la sección', () => {
    http.expectOne('/api/v1/sucursales').flush([]);
    const seccion = el().querySelector('#sucursales') as HTMLElement & { scrollIntoView: () => void };
    seccion.scrollIntoView = vi.fn();
    component.scrollToSection('sucursales');
    expect(seccion.scrollIntoView).toHaveBeenCalledWith({ behavior: 'smooth', block: 'start' });
  });

  it('recurre a scrollToAnchor si la sección no existe', () => {
    http.expectOne('/api/v1/sucursales').flush([]);
    component.scrollToSection('seccion-inexistente');
    expect(mockViewportScroller.scrollToAnchor).toHaveBeenCalledWith('seccion-inexistente');
  });
});
