import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import {
  ATRIBUTOS_VISUALES,
  AtributoVisual,
  AtributosVisuales,
  EstadoIndice,
  NOMBRE_ATRIBUTO,
  PrendaIndice,
  VOCABULARIO_VISUAL,
  chipsDeAtributos,
  textoValor,
} from '../modelos/busqueda-visual.model';
import { BusquedaVisualService, mensajeDeError } from '../servicios/busqueda-visual.service';

const VACIO: AtributosVisuales = {
  tipo_prenda: null,
  color_dominante: null,
  colores_secundarios: [],
  estampado: null,
  largo: null,
  silueta: null,
  manga: null,
  escote: null,
  tejido: null,
};

/** CU-I01 · Panel del administrador: estado del índice visual, indexación por lotes y corrección (AC-11/13). */
@Component({
  selector: 'app-indice-visual-admin',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './indice-visual-admin.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class IndiceVisualAdminComponent implements OnInit {
  private readonly servicio = inject(BusquedaVisualService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly prendas = signal<PrendaIndice[]>([]);
  protected readonly filtro = signal<EstadoIndice | null>(null);
  protected readonly cargando = signal(true);
  protected readonly indexando = signal(false);
  protected readonly progreso = signal<string | null>(null);
  protected readonly fallosLote = signal<{ id_producto: number; motivo: string }[]>([]);
  protected readonly error = signal<string | null>(null);
  protected readonly editando = signal<number | null>(null);
  protected readonly borrador = signal<AtributosVisuales>(VACIO);
  protected readonly guardando = signal(false);

  protected readonly atributos = ATRIBUTOS_VISUALES;
  protected readonly vocabulario = VOCABULARIO_VISUAL;
  protected readonly nombreAtributo = NOMBRE_ATRIBUTO;
  protected readonly textoValor = textoValor;
  protected readonly chips = chipsDeAtributos;

  protected readonly conteo = computed(() => {
    const c = { pendiente: 0, indexado: 0, fallido: 0 };
    for (const p of this.prendas()) {
      c[p.estado]++;
    }
    return c;
  });
  protected readonly visibles = computed(() => {
    const f = this.filtro();
    return f ? this.prendas().filter((p) => p.estado === f) : this.prendas();
  });

  ngOnInit(): void {
    this.cargar();
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.servicio
      .listarIndice()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (lista) => {
          this.prendas.set(lista);
          this.cargando.set(false);
        },
        error: (e: unknown) => {
          this.error.set(mensajeDeError(e));
          this.cargando.set(false);
        },
      });
  }

  /** Indexa por lotes de 10 hasta que no queden pendientes (AC-11), mostrando el progreso. */
  protected indexar(incluirFallidas = false): void {
    this.indexando.set(true);
    this.error.set(null);
    this.fallosLote.set([]);
    this.progreso.set('Indexando…');
    this.siguienteLote(incluirFallidas, 0, Number.POSITIVE_INFINITY);
  }

  private siguienteLote(incluirFallidas: boolean, acumuladas: number, pendientesAntes: number): void {
    this.servicio
      .indexar(incluirFallidas)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (r) => {
          const total = acumuladas + r.indexadas;
          this.fallosLote.update((f) => [...f, ...r.fallidas]);
          this.progreso.set(`${total} indexadas · ${r.pendientes_restantes} pendientes`);
          // Sigue mientras queden pendientes y bajen; si no bajan (IA caída), se detiene.
          if (r.pendientes_restantes > 0 && r.pendientes_restantes < pendientesAntes) {
            this.siguienteLote(incluirFallidas, total, r.pendientes_restantes);
          } else {
            this.indexando.set(false);
            this.cargar();
          }
        },
        error: (e: unknown) => {
          this.error.set(mensajeDeError(e));
          this.indexando.set(false);
          this.cargar();
        },
      });
  }

  protected editar(prenda: PrendaIndice): void {
    this.editando.set(prenda.id_producto);
    this.borrador.set({ ...VACIO, ...(prenda.atributos ?? {}) });
  }

  protected cambiar(atributo: AtributoVisual, evento: Event): void {
    const valor = (evento.target as HTMLSelectElement).value;
    this.borrador.update((b) => ({ ...b, [atributo]: valor || null }));
  }

  protected guardar(): void {
    const id = this.editando();
    if (id === null) {
      return;
    }
    this.guardando.set(true);
    this.servicio
      .corregir(id, this.borrador())
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (actualizada) => {
          this.prendas.update((lista) => lista.map((p) => (p.id_producto === id ? actualizada : p)));
          this.editando.set(null);
          this.guardando.set(false);
        },
        error: (e: unknown) => {
          this.error.set(mensajeDeError(e));
          this.guardando.set(false);
        },
      });
  }
}
