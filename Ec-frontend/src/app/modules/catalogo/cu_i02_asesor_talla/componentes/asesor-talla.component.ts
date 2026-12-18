import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  effect,
  inject,
  input,
  model,
  output,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';

import { RutaPortalPipe } from '../../../../core/tenant/ruta-portal.pipe';
import { AsesorTalla, MEDIDAS, TEXTO_CALCE, TEXTO_CONFIANZA, textoRango } from '../modelos/asesor-talla.model';
import { AsesorTallaService } from '../servicios/asesor-talla.service';

/**
 * CU-I02 · Asesor de talla en el detalle de prenda: talla recomendada con su motivo (AC-1/AC-2), invitación a
 * completar medidas (AC-3) y guía de tallas de la categoría (AC-7). No añade nada a la bolsa (AC-5).
 */
@Component({
  selector: 'app-asesor-talla',
  standalone: true,
  imports: [RouterLink, RutaPortalPipe],
  templateUrl: './asesor-talla.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AsesorTallaComponent {
  private readonly servicio = inject(AsesorTallaService);
  private readonly destroyRef = inject(DestroyRef);

  readonly idProducto = input.required<number>();
  /** Abierta desde fuera también (enlaces «Guía de tallas» del detalle). */
  readonly guiaAbierta = model(false);
  /** AC-5: el detalle selecciona esta talla; no se añade a la bolsa. */
  readonly elegirTalla = output<number>();
  /** Si la categoría tiene guía de tallas: el detalle solo muestra sus enlaces cuando la hay. */
  readonly hayGuia = output<boolean>();

  protected readonly asesor = signal<AsesorTalla | null>(null);
  protected readonly medidas = MEDIDAS;
  protected readonly textoConfianza = TEXTO_CONFIANZA;
  protected readonly textoCalce = TEXTO_CALCE;
  protected readonly textoRango = textoRango;

  private peticion?: Subscription;

  constructor() {
    effect(() => {
      const id = this.idProducto();
      this.peticion?.unsubscribe();
      this.asesor.set(null);
      this.peticion = this.servicio
        .recomendar(id)
        .pipe(takeUntilDestroyed(this.destroyRef))
        .subscribe({
          next: (r) => {
            this.asesor.set(r);
            this.hayGuia.emit(!!r.guia);
          },
          error: () => {
            this.asesor.set(null); // sin asesor, el detalle sigue igual
            this.hayGuia.emit(false);
          },
        });
    });
  }

  protected elegir(): void {
    const r = this.asesor()?.recomendacion;
    if (r) {
      this.elegirTalla.emit(r.id_talla);
    }
  }
}
