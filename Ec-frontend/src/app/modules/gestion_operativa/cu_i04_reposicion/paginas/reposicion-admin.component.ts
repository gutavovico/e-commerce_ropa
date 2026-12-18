import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import {
  OBJETIVO,
  ResultadoReposicion,
  TransferenciaSugerida,
  VENTANA,
} from '../modelos/reposicion.model';
import { ReposicionService } from '../servicios/reposicion.service';

function mensaje(e: unknown): string {
  if (e instanceof HttpErrorResponse) {
    const d = (e.error as { detail?: unknown } | null)?.detail;
    if (typeof d === 'string' && d) return d;
    if (Array.isArray(d) && (d[0] as { msg?: string })?.msg) return (d[0] as { msg: string }).msg;
    if (e.status === 0) return 'Sin conexión con el servidor.';
  }
  return 'No se pudo completar la operación.';
}

function acotar(valor: number, min: number, max: number, defecto: number): number {
  if (!Number.isFinite(valor)) return defecto;
  return Math.min(max, Math.max(min, Math.round(valor)));
}

/** Clave estable de una transferencia sugerida (no tiene id: se calcula al pedirla). */
export function claveTransferencia(t: TransferenciaSugerida): string {
  return `${t.id_sucursal_origen}-${t.id_sucursal_destino}-${t.id_variante}-${t.id_temporada}`;
}

/** CU-I04 · Reposición sugerida y transferencias entre sucursales (administrador y encargado). */
@Component({
  selector: 'app-reposicion-admin',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './reposicion-admin.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ReposicionAdminComponent implements OnInit {
  private readonly servicio = inject(ReposicionService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly VENTANA = VENTANA;
  protected readonly OBJETIVO = OBJETIVO;
  protected readonly clave = claveTransferencia;

  protected readonly ventana = signal<number>(VENTANA.defecto);
  protected readonly objetivo = signal<number>(OBJETIVO.defecto);
  protected readonly resultado = signal<ResultadoReposicion | null>(null);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly mensaje = signal<string | null>(null);
  /** Transferencia pendiente de confirmar (clave) y la que se está enviando. */
  protected readonly confirmando = signal<string | null>(null);
  protected readonly enviando = signal<string | null>(null);

  ngOnInit(): void {
    this.cargar();
  }

  protected cambiarVentana(evento: Event): void {
    this.ventana.set(acotar(Number((evento.target as HTMLInputElement).value), VENTANA.min, VENTANA.max, VENTANA.defecto));
  }

  protected cambiarObjetivo(evento: Event): void {
    this.objetivo.set(acotar(Number((evento.target as HTMLInputElement).value), OBJETIVO.min, OBJETIVO.max, OBJETIVO.defecto));
  }

  /** `conservarError`: tras un 409 al aprobar se recalcula sin borrar el motivo del rechazo. */
  protected cargar(conservarError = false): void {
    this.cargando.set(true);
    if (!conservarError) this.error.set(null);
    this.confirmando.set(null);
    this.servicio
      .sugerencias(this.ventana(), this.objetivo())
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (r) => {
          this.resultado.set(r);
          this.cargando.set(false);
        },
        error: (e: unknown) => {
          this.error.set(mensaje(e));
          this.cargando.set(false);
        },
      });
  }

  protected pedirConfirmacion(t: TransferenciaSugerida): void {
    this.mensaje.set(null);
    this.error.set(null);
    this.confirmando.set(claveTransferencia(t));
  }

  protected cancelar(): void {
    this.confirmando.set(null);
  }

  protected aprobar(t: TransferenciaSugerida): void {
    const clave = claveTransferencia(t);
    this.enviando.set(clave);
    this.servicio
      .aprobar({
        id_sucursal_origen: t.id_sucursal_origen,
        id_sucursal_destino: t.id_sucursal_destino,
        id_variante: t.id_variante,
        id_temporada: t.id_temporada,
        cantidad: t.cantidad,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (c) => {
          this.enviando.set(null);
          this.mensaje.set(
            `Transferidas ${c.cantidad_transferida} uds de ${c.sku} de ${t.origen} a ${t.destino}. ` +
              `Quedan ${c.saldo_origen_nuevo} en origen y ${c.saldo_destino_nuevo} en destino.`,
          );
          this.cargar(); // las sugerencias cambian con el nuevo stock
        },
        error: (e: unknown) => {
          this.enviando.set(null);
          this.confirmando.set(null);
          this.error.set(mensaje(e));
          this.cargar(true);
        },
      });
  }

  protected exportar(): void {
    this.servicio
      .csv(this.ventana(), this.objetivo())
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (blob) => {
          const url = URL.createObjectURL(blob);
          const enlace = document.createElement('a');
          enlace.href = url;
          enlace.download = `reposicion_${this.ventana()}d.csv`;
          enlace.click();
          URL.revokeObjectURL(url);
        },
        error: (e: unknown) => this.error.set(mensaje(e)),
      });
  }

  protected variante(t: { talla: string | null; color: string | null }): string {
    return [t.talla, t.color].filter(Boolean).join(' · ');
  }

  /** «1.00» → «1»; «12.50» → «12.5». Solo presentación, sin recalcular. */
  protected dias(valor: string): string {
    return valor.replace(/\.?0+$/, '');
  }
}
