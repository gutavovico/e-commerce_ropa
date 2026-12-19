import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';

import { ImagenPrendaComponent } from './imagen-prenda.component';

describe('ImagenPrendaComponent (pulido 1)', () => {
  function crear(src: string | null) {
    const f = TestBed.createComponent(ImagenPrendaComponent);
    f.componentRef.setInput('src', src);
    f.componentRef.setInput('alt', 'Vestido midi');
    f.detectChanges();
    return f.nativeElement as HTMLElement;
  }

  it('muestra la foto real', () => {
    expect(crear('/img/1.jpg').querySelector('img')?.getAttribute('src')).toBe('/img/1.jpg');
  });

  it('sin foto, un recuadro neutro con el nombre y nunca una foto de stock', () => {
    const el = crear(null);
    expect(el.querySelector('img')).toBeNull();
    expect(el.querySelector('.sin-imagen')?.textContent).toContain('Vestido midi');
  });
});
