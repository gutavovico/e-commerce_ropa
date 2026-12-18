import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import {
  CalcePrenda,
  CategoriaAdmin,
  FilaGuiaEntrada,
  GuiaTallas,
  MEDIDAS,
  Medida,
  TallaAdmin,
  TEXTO_CALCE,
  textoRango,
} from '../modelos/asesor-talla.model';
import { AsesorTallaService, mensajeErrorAsesor } from '../servicios/asesor-talla.service';

type Rangos = Record<Medida, { min: number | null; max: number | null }>;

const vacio = (): Rangos => ({
  busto: { min: null, max: null },
  cintura: { min: null, max: null },
  cadera: { min: null, max: null },
});

/** CU-I02 · Panel del administrador: guía de tallas por categoría (AC-9) e informe de calce (AC-10). */
@Component({
  selector: 'app-asesor-talla-admin',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './asesor-talla-admin.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AsesorTallaAdminComponent implements OnInit {
  private readonly servicio = inject(AsesorTallaService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly categorias = signal<CategoriaAdmin[]>([]);
  protected readonly tallas = signal<TallaAdmin[]>([]);
  protected readonly guias = signal<GuiaTallas[]>([]);
  protected readonly calce = signal<CalcePrenda[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly mensaje = signal<string | null>(null);

  /** Categoría en edición y sus filas: id_talla -> rangos (solo las tallas marcadas). */
  protected readonly categoriaEditada = signal<number | null>(null);
  protected readonly filas = signal<Map<number, Rangos>>(new Map());
  protected readonly guardando = signal(false);

  protected readonly medidas = MEDIDAS;
  protected readonly textoRango = textoRango;
  protected readonly textoCalce = TEXTO_CALCE;

  protected readonly tallasOrdenadas = computed(() => [...this.tallas()].sort((a, b) => a.orden - b.orden));
  protected readonly nombreCategoria = computed(() => {
    const id = this.categoriaEditada();
    return this.categorias().find((c) => c.id_categoria === id)?.nombre ?? '';
  });

  ngOnInit(): void {
    forkJoin({
      categorias: this.servicio.categorias(),
      tallas: this.servicio.tallas(),
      guias: this.servicio.listarGuias(),
      calce: this.servicio.calce(),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (r) => {
          this.categorias.set(r.categorias);
          this.tallas.set(r.tallas);
          this.guias.set(r.guias);
          this.calce.set(r.calce);
          this.cargando.set(false);
        },
        error: (e: unknown) => {
          this.error.set(mensajeErrorAsesor(e));
          this.cargando.set(false);
        },
      });
  }

  protected guiaDe(idCategoria: number): GuiaTallas | undefined {
    return this.guias().find((g) => g.id_categoria === idCategoria);
  }

  protected editar(idCategoria: number): void {
    this.mensaje.set(null);
    this.error.set(null);
    const mapa = new Map<number, Rangos>();
    for (const fila of this.guiaDe(idCategoria)?.filas ?? []) {
      const r = vacio();
      for (const m of MEDIDAS) {
        const rango = fila[m];
        r[m] = { min: rango?.[0] ?? null, max: rango?.[1] ?? null };
      }
      mapa.set(fila.id_talla, r);
    }
    this.filas.set(mapa);
    this.categoriaEditada.set(idCategoria);
  }

  protected alternarTalla(idTalla: number): void {
    const mapa = new Map(this.filas());
    if (mapa.has(idTalla)) {
      mapa.delete(idTalla);
    } else {
      mapa.set(idTalla, vacio());
    }
    this.filas.set(mapa);
  }

  protected cambiar(idTalla: number, medida: Medida, extremo: 'min' | 'max', evento: Event): void {
    const texto = (evento.target as HTMLInputElement).value;
    const valor = texto === '' ? null : Number(texto);
    const mapa = new Map(this.filas());
    const r = mapa.get(idTalla);
    if (r) {
      mapa.set(idTalla, { ...r, [medida]: { ...r[medida], [extremo]: valor } });
      this.filas.set(mapa);
    }
  }

  protected guardar(): void {
    const id = this.categoriaEditada();
    if (id === null) return;
    const filas: FilaGuiaEntrada[] = [...this.filas().entries()].map(([id_talla, r]) => ({
      id_talla,
      busto_min: r.busto.min, busto_max: r.busto.max,
      cintura_min: r.cintura.min, cintura_max: r.cintura.max,
      cadera_min: r.cadera.min, cadera_max: r.cadera.max,
    }));
    if (filas.length === 0) {
      this.error.set('Marca al menos una talla con sus medidas.');
      return;
    }
    this.guardando.set(true);
    this.error.set(null);
    this.servicio
      .guardarGuia(id, filas)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (guia) => {
          this.guias.update((lista) => [...lista.filter((g) => g.id_categoria !== id), guia]);
          this.guardando.set(false);
          this.categoriaEditada.set(null);
          this.mensaje.set(`Guía de ${guia.categoria} guardada.`);
        },
        error: (e: unknown) => {
          this.guardando.set(false);
          this.error.set(mensajeErrorAsesor(e));
        },
      });
  }

  protected borrar(idCategoria: number): void {
    this.servicio
      .borrarGuia(idCategoria)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.guias.update((lista) => lista.filter((g) => g.id_categoria !== idCategoria));
          this.mensaje.set('Guía borrada.');
        },
        error: (e: unknown) => this.error.set(mensajeErrorAsesor(e)),
      });
  }
}
