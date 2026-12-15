import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  output,
  signal,
} from '@angular/core';
import { LowerCasePipe } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import { ImportePipe } from '../../../../core/tenant/moneda';
import { RutaPortalPipe } from '../../../../core/tenant/ruta-portal.pipe';
import {
  BusquedaVisualRespuesta,
  NOMBRE_ATRIBUTO,
  ResultadoVisual,
  chipsDeAtributos,
  textoParaBuscar,
} from '../modelos/busqueda-visual.model';
import { BusquedaVisualService, mensajeDeError } from '../servicios/busqueda-visual.service';

const TIPOS_ADMITIDOS = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_BYTES = 5 * 1024 * 1024;

/**
 * CU-I01 · Botón «Buscar por foto» de la pantalla Buscar y sus resultados. Solo se muestra si el
 * backend dice que la búsqueda está disponible (plan y clave de IA; AC-7).
 */
@Component({
  selector: 'app-busqueda-visual',
  standalone: true,
  imports: [ImportePipe, LowerCasePipe, RouterLink, RutaPortalPipe],
  templateUrl: './busqueda-visual.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BusquedaVisualComponent implements OnInit {
  private readonly servicio = inject(BusquedaVisualService);
  private readonly destroyRef = inject(DestroyRef);

  /** AC-4: sin coincidencias, pide a la pantalla Buscar una búsqueda por texto con estos atributos. */
  readonly buscarTexto = output<string>();

  protected readonly disponible = signal(false);
  protected readonly abierto = signal(false);
  protected readonly arrastrando = signal(false);
  protected readonly buscando = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly vistaPrevia = signal<string | null>(null);
  protected readonly respuesta = signal<BusquedaVisualRespuesta | null>(null);

  protected readonly chips = computed(() => {
    const r = this.respuesta();
    return r ? chipsDeAtributos(r.atributos_reconocidos) : [];
  });
  protected readonly textoSugerido = computed(() => {
    const r = this.respuesta();
    return r ? textoParaBuscar(r.atributos_reconocidos) : '';
  });
  protected readonly nombreAtributo = NOMBRE_ATRIBUTO;

  ngOnInit(): void {
    this.destroyRef.onDestroy(() => this.liberarVistaPrevia());
    this.servicio
      .estado()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (estado) => this.disponible.set(estado.disponible),
        error: () => this.disponible.set(false),
      });
  }

  protected alternar(): void {
    this.abierto.update((v) => !v);
  }

  protected alElegirArchivo(evento: Event): void {
    const entrada = evento.target as HTMLInputElement;
    const archivo = entrada.files?.[0];
    entrada.value = ''; // permite volver a elegir la misma foto
    if (archivo) {
      this.buscar(archivo);
    }
  }

  protected alArrastrar(evento: DragEvent, encima: boolean): void {
    evento.preventDefault();
    this.arrastrando.set(encima);
  }

  protected alSoltar(evento: DragEvent): void {
    evento.preventDefault();
    this.arrastrando.set(false);
    const archivo = evento.dataTransfer?.files?.[0];
    if (archivo) {
      this.buscar(archivo);
    }
  }

  /** AC-5 en el cliente: se valida antes de enviar (el servidor vuelve a validar por la firma). */
  protected buscar(archivo: File): void {
    this.error.set(null);
    this.respuesta.set(null);
    if (!TIPOS_ADMITIDOS.includes(archivo.type) || archivo.size > MAX_BYTES) {
      this.error.set('La foto debe ser JPEG, PNG o WebP y pesar como máximo 5 MB.');
      return;
    }
    this.mostrarVistaPrevia(archivo);
    this.buscando.set(true);
    this.servicio
      .buscar(archivo, archivo.name || 'foto')
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (respuesta) => {
          this.respuesta.set(respuesta);
          this.buscando.set(false);
        },
        error: (e: unknown) => {
          this.error.set(mensajeDeError(e));
          this.buscando.set(false);
        },
      });
  }

  protected buscarPorTexto(): void {
    const texto = this.textoSugerido();
    if (texto) {
      this.buscarTexto.emit(texto);
      this.cerrar();
    }
  }

  protected cerrar(): void {
    this.abierto.set(false);
    this.respuesta.set(null);
    this.error.set(null);
    this.liberarVistaPrevia();
  }

  protected stockTotal(resultado: ResultadoVisual): number {
    return resultado.sucursales.reduce((total, s) => total + s.cantidad, 0);
  }

  private mostrarVistaPrevia(archivo: File): void {
    this.liberarVistaPrevia();
    if (typeof URL.createObjectURL === 'function') {
      this.vistaPrevia.set(URL.createObjectURL(archivo));
    }
  }

  private liberarVistaPrevia(): void {
    const url = this.vistaPrevia();
    if (url && typeof URL.revokeObjectURL === 'function') {
      URL.revokeObjectURL(url);
    }
    this.vistaPrevia.set(null);
  }
}
