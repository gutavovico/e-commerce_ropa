import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  computed,
  effect,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { PerfilClienteActualizar } from '../../../autenticacion_seguridad/cu04_gestionar_perfil/modelos/perfil.dto';
import { PerfilService } from '../../../autenticacion_seguridad/cu04_gestionar_perfil/servicios/perfil.service';
import { mensajeErrorAsesor } from '../servicios/asesor-talla.service';

type CampoMedida = 'altura_cm' | 'busto_cm' | 'cintura_cm' | 'cadera_cm';

interface FormMedidas {
  altura_cm: FormControl<number | null>;
  busto_cm: FormControl<number | null>;
  cintura_cm: FormControl<number | null>;
  cadera_cm: FormControl<number | null>;
}

const contorno = [Validators.min(50), Validators.max(200), Validators.pattern(/^\d+$/)];

/** CU-I02 · «Mis medidas» en el perfil del cliente (AC-6). Opcionales y borrables; solo las ve el cliente. */
@Component({
  selector: 'app-mis-medidas',
  standalone: true,
  imports: [ReactiveFormsModule],
  templateUrl: './mis-medidas.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MisMedidasComponent {
  private readonly perfilService = inject(PerfilService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly campos: { clave: CampoMedida; etiqueta: string; min: number; max: number }[] = [
    { clave: 'altura_cm', etiqueta: 'Altura', min: 120, max: 220 },
    { clave: 'busto_cm', etiqueta: 'Busto', min: 50, max: 200 },
    { clave: 'cintura_cm', etiqueta: 'Cintura', min: 50, max: 200 },
    { clave: 'cadera_cm', etiqueta: 'Cadera', min: 50, max: 200 },
  ];

  protected readonly form = new FormGroup<FormMedidas>({
    altura_cm: new FormControl<number | null>(null, [Validators.min(120), Validators.max(220), Validators.pattern(/^\d+$/)]),
    busto_cm: new FormControl<number | null>(null, contorno),
    cintura_cm: new FormControl<number | null>(null, contorno),
    cadera_cm: new FormControl<number | null>(null, contorno),
  });

  protected readonly guardando = signal(false);
  protected readonly mensaje = signal<string | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly tieneMedidas = computed(() => {
    const p = this.perfilService.perfil();
    return !!p && [p.altura_cm, p.busto_cm, p.cintura_cm, p.cadera_cm].some((v) => v != null);
  });

  constructor() {
    effect(() => {
      const p = this.perfilService.perfil();
      if (p) {
        this.form.reset({
          altura_cm: p.altura_cm ?? null,
          busto_cm: p.busto_cm ?? null,
          cintura_cm: p.cintura_cm ?? null,
          cadera_cm: p.cadera_cm ?? null,
        });
      }
    });
  }

  protected guardar(): void {
    this.mensaje.set(null);
    this.error.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      this.error.set('Revisa las medidas: deben ser números enteros dentro del rango indicado.');
      return;
    }
    const valores = this.form.getRawValue();
    const datos: PerfilClienteActualizar = {};
    for (const campo of this.campos) {
      const v = valores[campo.clave];
      if (v != null && `${v}` !== '') {
        datos[campo.clave] = Number(v);
      }
    }
    if (Object.keys(datos).length === 0) {
      this.error.set('Escribe al menos una medida.');
      return;
    }
    this.guardando.set(true);
    this.perfilService
      .actualizarPerfil(datos)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.guardando.set(false);
          this.mensaje.set('Medidas guardadas. Las usaremos para recomendarte tu talla.');
        },
        error: (e: unknown) => {
          this.guardando.set(false);
          this.error.set(e instanceof Error ? e.message : mensajeErrorAsesor(e));
        },
      });
  }

  protected borrar(): void {
    this.mensaje.set(null);
    this.error.set(null);
    this.perfilService
      .borrarMedidas()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => this.mensaje.set('Medidas borradas.'),
        error: (e: unknown) => this.error.set(mensajeErrorAsesor(e)),
      });
  }
}
