import { Injectable, inject, signal } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, catchError, of, tap } from 'rxjs';
import {
  ColeccionDetalle,
  ColeccionResumen,
  ColeccionesActivasResponse,
  ColorSwatch,
  ProductoColeccionItem,
} from '../modelos/colecciones.modelos';

/**
 * CU36 · Colecciones de la tienda.
 *
 * Pulido 1: todo sale del servidor. Se quitó la colección «canónica» escrita a mano (con prendas, precios y fotos de
 * stock) que se mostraba mientras cargaba y cuando fallaba la red, también en el portal de otras empresas; y los
 * rótulos, colores e imágenes deducidos del nombre. Sin datos, la página muestra su estado vacío o el error.
 */
@Injectable({ providedIn: 'root' })
export class ColeccionesService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = '/api/v1/colecciones';

  readonly cargando = signal<boolean>(true);
  readonly cargandoDetalle = signal<boolean>(false);
  readonly coleccionDestacada = signal<ColeccionResumen | null>(null);
  readonly otrasColecciones = signal<ColeccionResumen[]>([]);
  readonly temporadaActivaNombre = signal<string>('');
  readonly totalColecciones = signal<number>(0);
  readonly coleccionDetalle = signal<ColeccionDetalle | null>(null);
  readonly error = signal<string | null>(null);

  cargarColeccionesActivas(): Observable<ColeccionesActivasResponse | null> {
    this.cargando.set(true);
    this.error.set(null);

    return this.http.get<ColeccionesActivasResponse>(`${this.baseUrl}/activas`).pipe(
      tap((res) => {
        const destacada = res.coleccion_destacada ? this.conColores(res.coleccion_destacada) : null;
        const otras = (res.otras_colecciones || []).map((c) => this.conColores(c));
        this.coleccionDestacada.set(destacada);
        this.otrasColecciones.set(otras);
        this.temporadaActivaNombre.set(res.temporada_activa_nombre || '');
        this.totalColecciones.set(res.total_colecciones ?? otras.length + (destacada ? 1 : 0));
        this.cargando.set(false);
      }),
      catchError(() => {
        this.coleccionDestacada.set(null);
        this.otrasColecciones.set([]);
        this.totalColecciones.set(0);
        this.error.set('No se pudieron cargar las colecciones. Intenta de nuevo.');
        this.cargando.set(false);
        return of(null);
      }),
    );
  }

  cargarDetalleColeccion(idColeccion: number): Observable<ColeccionDetalle | null> {
    this.cargandoDetalle.set(true);
    this.error.set(null);

    return this.http.get<ColeccionDetalle>(`${this.baseUrl}/${idColeccion}/productos`).pipe(
      tap((detalle) => {
        this.coleccionDetalle.set({
          ...detalle,
          productos: (detalle.productos || []).map((p) => this.productoConColores(p)),
        });
        this.cargandoDetalle.set(false);
      }),
      catchError((err: HttpErrorResponse) => {
        this.error.set(
          err.status === 404
            ? 'La colección solicitada no existe o no se encuentra disponible.'
            : 'Error al cargar las piezas de la colección. Intente nuevamente.',
        );
        this.coleccionDetalle.set(null);
        this.cargandoDetalle.set(false);
        return of(null);
      }),
    );
  }

  private conColores(col: ColeccionResumen): ColeccionResumen {
    return { ...col, piezas_clave: (col.piezas_clave || []).map((p) => this.productoConColores(p)) };
  }

  /** Muestras de color solo de las variantes reales (con su código hex si lo tiene). */
  private productoConColores(p: ProductoColeccionItem): ProductoColeccionItem {
    const colores: ColorSwatch[] = [];
    for (const v of p.variantes || []) {
      if (v.color && !colores.some((c) => c.nombre === v.color)) {
        colores.push({ nombre: v.color, hex: v.codigo_hex ?? null });
      }
    }
    return { ...p, colores };
  }
}
