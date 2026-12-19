import { DOCUMENT } from '@angular/common';
import {
  ChangeDetectionStrategy, Component, DestroyRef, OnInit, computed, inject, signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { filter, fromEvent, interval, merge } from 'rxjs';

import { ImportePipe } from '../../../../../core/tenant/moneda';
import { DetalleSalud, EmpresaSalud, PanelSalud, Semaforo } from '../../modelos/salud-empresas.model';
import { SaludEmpresasService } from '../../servicios/salud-empresas.service';

/** Cada cuánto se refresca el panel mientras está abierto y visible (AC-8). */
export const INTERVALO_REFRESCO_MS = 60_000;

const ETIQUETAS: Record<Semaforo, string> = {
  sana: 'Sana', observacion: 'En observación', riesgo: 'En riesgo', baja: 'De baja',
};
const COMPONENTES: { clave: string; nombre: string; max: number }[] = [
  { clave: 'comercial', nombre: 'Ventas', max: 35 },
  { clave: 'personal', nombre: 'Uso del personal', max: 25 },
  { clave: 'operativa', nombre: 'Actividad', max: 15 },
  { clave: 'suscripcion', nombre: 'Suscripción', max: 25 },
];

/** CU-I06 · Pestaña «Salud» del panel del super administrador. Se refresca sola sin recargar la página. */
@Component({
  selector: 'app-salud-empresas',
  standalone: true,
  imports: [ImportePipe],
  templateUrl: './salud-empresas.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SaludEmpresasComponent implements OnInit {
  private readonly servicio = inject(SaludEmpresasService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly documento = inject(DOCUMENT);

  protected readonly panel = signal<PanelSalud | null>(null);
  protected readonly detalle = signal<DetalleSalud | null>(null);
  protected readonly seleccionada = signal<number | null>(null);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly falloRefresco = signal(false);

  protected readonly etiquetas = ETIQUETAS;
  protected readonly componentes = COMPONENTES;
  protected readonly actualizado = computed(() => {
    const p = this.panel();
    return p ? horaBolivia(p.resumen.generado_en) : null;
  });
  protected readonly maxVentasSemana = computed(() =>
    Math.max(1, ...(this.detalle()?.ventas_semanales.map((s) => s.ventas) ?? [0])),
  );

  ngOnInit(): void {
    this.cargar(false);
    const visible = () => this.documento.visibilityState === 'visible';
    merge(
      interval(INTERVALO_REFRESCO_MS).pipe(filter(visible)),
      fromEvent(this.documento, 'visibilitychange').pipe(filter(visible)),
    )
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.cargar(true));
  }

  /** `silencioso`: refresco automático; no vacía la vista y un fallo conserva los datos. */
  protected cargar(silencioso: boolean): void {
    if (!silencioso) this.cargando.set(true);
    this.servicio.panel().pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (p) => {
        this.panel.set(p);
        this.error.set(null);
        this.falloRefresco.set(false);
        this.cargando.set(false);
      },
      error: () => {
        if (this.panel()) this.falloRefresco.set(true);
        else this.error.set('No se pudo cargar la salud de las empresas.');
        this.cargando.set(false);
      },
    });
    const id = this.seleccionada();
    if (id !== null) this.cargarDetalle(id);
  }

  protected abrir(e: EmpresaSalud): void {
    if (this.seleccionada() === e.id_tenant) {
      this.cerrar();
      return;
    }
    this.seleccionada.set(e.id_tenant);
    this.detalle.set(null);
    this.cargarDetalle(e.id_tenant);
  }

  protected cerrar(): void {
    this.seleccionada.set(null);
    this.detalle.set(null);
  }

  private cargarDetalle(id: number): void {
    this.servicio.detalle(id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (d) => {
        if (this.seleccionada() === d.empresa.id_tenant) this.detalle.set(d);
      },
      error: () => {
        if (this.detalle()) this.falloRefresco.set(true);
        else this.error.set('No se pudo cargar el detalle de la empresa.');
      },
    });
  }

  protected claseSemaforo(s: Semaforo): string {
    return {
      sana: 'bg-emerald-100 text-emerald-900',
      observacion: 'bg-amber-100 text-amber-900',
      riesgo: 'bg-red-100 text-red-900',
      baja: 'bg-neutral-200 text-neutral-600',
    }[s];
  }

  protected tendencia(r: PanelSalud['resumen']): string {
    if (r.ventas_30_previos === 0) return r.ventas_30 > 0 ? 'Sin ventas en los 30 días anteriores' : 'Sin ventas en 60 días';
    const pct = Math.round(((r.ventas_30 - r.ventas_30_previos) / r.ventas_30_previos) * 100);
    return `${pct >= 0 ? '+' : ''}${pct} % frente a los 30 días anteriores`;
  }

  protected fecha(iso: string | null): string {
    if (!iso) return '—';
    const [a, m, d] = iso.slice(0, 10).split('-');
    return `${d}/${m}/${a}`;
  }
}

function horaBolivia(iso: string): string {
  return new Intl.DateTimeFormat('es-BO', {
    hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'America/La_Paz',
  }).format(new Date(iso));
}
