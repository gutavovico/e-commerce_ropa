import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  computed,
  effect,
  inject,
  input,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';

import { ImportePipe } from '../../../../core/tenant/moneda';
import { RutaPortalPipe } from '../../../../core/tenant/ruta-portal.pipe';
import { LoginService } from '../../../autenticacion_seguridad/cu02_iniciar_sesion/servicios/login.service';
import { Look, PrendaLook, TEXTO_ROL, variantePorDefecto } from '../modelos/outfits.model';
import { OutfitsService, ResultadoPrendaBolsa } from '../servicios/outfits.service';

/**
 * CU-I03 · «Completa el look» en el detalle de prenda: hasta 3 looks (AC-1/AC-2) y «Añadir el look a la bolsa» con
 * la talla preseleccionada por el asesor (AC-5). Si no hay looks no se muestra nada (AC-4).
 */
@Component({
  selector: 'app-completa-el-look',
  standalone: true,
  imports: [ImportePipe, RouterLink, RutaPortalPipe],
  templateUrl: './completa-el-look.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CompletaElLookComponent {
  private readonly servicio = inject(OutfitsService);
  private readonly login = inject(LoginService, { optional: true });
  private readonly destroyRef = inject(DestroyRef);

  readonly idProducto = input.required<number>();

  protected readonly looks = signal<Look[]>([]);
  /** Índice del look cuyo panel «Añadir a la bolsa» está abierto. */
  protected readonly abierto = signal<number | null>(null);
  /** id_producto → id_variante elegida en el panel abierto. */
  protected readonly elecciones = signal<Record<number, number | null>>({});
  protected readonly anadiendo = signal(false);
  protected readonly resultado = signal<ResultadoPrendaBolsa[] | null>(null);
  protected readonly textoRol = TEXTO_ROL;
  protected readonly haySesion = computed(() => this.login?.estaAutenticado() ?? false);

  private peticion?: Subscription;

  constructor() {
    effect(() => {
      const id = this.idProducto();
      this.peticion?.unsubscribe();
      this.looks.set([]);
      this.cerrar();
      this.peticion = this.servicio
        .looksDe(id)
        .pipe(takeUntilDestroyed(this.destroyRef))
        .subscribe({ next: (r) => this.looks.set(r.looks), error: () => this.looks.set([]) });
    });
  }

  protected abrir(indice: number): void {
    const elecciones: Record<number, number | null> = {};
    for (const p of this.looks()[indice].prendas) {
      elecciones[p.id_producto] = variantePorDefecto(p)?.id_variante ?? null;
    }
    this.elecciones.set(elecciones);
    this.resultado.set(null);
    this.abierto.set(indice);
  }

  protected cerrar(): void {
    this.abierto.set(null);
    this.resultado.set(null);
  }

  protected elegir(idProducto: number, evento: Event): void {
    const valor = (evento.target as HTMLSelectElement).value;
    this.elecciones.update((e) => ({ ...e, [idProducto]: valor ? Number(valor) : null }));
  }

  protected disponibles(prenda: PrendaLook) {
    return prenda.variantes.filter((v) => v.disponible);
  }

  protected confirmar(): void {
    const indice = this.abierto();
    if (indice === null) return;
    const elecciones = this.elecciones();
    const prendas = this.looks()[indice].prendas
      .filter((p) => elecciones[p.id_producto] != null)
      .map((p) => ({ id_producto: p.id_producto, nombre: p.nombre, id_variante: elecciones[p.id_producto]! }));
    if (prendas.length === 0) return;
    this.anadiendo.set(true);
    this.servicio
      .anadirLook(prendas)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((r) => {
        this.resultado.set(r);
        this.anadiendo.set(false);
      });
  }

  protected anadidas(): number {
    return (this.resultado() ?? []).filter((r) => r.ok).length;
  }
}
