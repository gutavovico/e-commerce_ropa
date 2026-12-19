import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/**
 * Foto real de una prenda o colección; sin imagen, un recuadro neutro con su nombre.
 * Pulido 1 (R-F): nunca una foto de stock como respaldo — sería mostrar una prenda que la tienda no vende.
 */
@Component({
  selector: 'app-imagen-prenda',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'block w-full h-full' },
  template: `
    @if (src()) {
      <img [src]="src()" [alt]="alt()" [class]="clase()" loading="lazy" />
    } @else {
      <div class="sin-imagen w-full h-full flex items-center justify-center bg-stone-100 text-stone-400 text-xs text-center p-4"
        role="img" [attr.aria-label]="alt()">
        {{ alt() }}
      </div>
    }
  `,
})
export class ImagenPrendaComponent {
  readonly src = input<string | null | undefined>(null);
  readonly alt = input<string>('');
  readonly clase = input<string>('w-full h-full object-cover');
}
