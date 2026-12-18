import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { CategoriaRol, LookCurado, ROLES_OUTFIT, RolOutfit, TEXTO_ROL } from '../modelos/outfits.model';
import { OutfitsService } from '../servicios/outfits.service';

interface ProductoAdmin {
  id_producto: number;
  nombre: string;
  id_categoria: number;
}

function mensaje(e: unknown): string {
  if (e instanceof HttpErrorResponse) {
    const d = (e.error as { detail?: unknown } | null)?.detail;
    if (typeof d === 'string' && d) return d;
    if (Array.isArray(d) && (d[0] as { msg?: string })?.msg) return (d[0] as { msg: string }).msg;
  }
  return 'No se pudo completar la operación.';
}

/** CU-I03 · Panel del administrador: rol de cada categoría (AC-8) y looks curados (AC-9). */
@Component({
  selector: 'app-outfits-admin',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './outfits-admin.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OutfitsAdminComponent implements OnInit {
  private readonly servicio = inject(OutfitsService);
  private readonly http = inject(HttpClient);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly categorias = signal<CategoriaRol[]>([]);
  protected readonly looks = signal<LookCurado[]>([]);
  protected readonly productos = signal<ProductoAdmin[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly mensaje = signal<string | null>(null);

  /** Editor de look: `null` cerrado, `0` nuevo, `id` editando. */
  protected readonly editando = signal<number | null>(null);
  protected readonly nombre = signal('');
  protected readonly activo = signal(true);
  protected readonly seleccion = signal<number[]>([]);

  protected readonly roles = ROLES_OUTFIT;
  protected readonly textoRol = TEXTO_ROL;

  /** Prendas con rol (propio o heredado): las únicas que pueden ir en un look. */
  protected readonly prendasConRol = computed(() => {
    const rolPorCategoria = new Map(this.categorias().map((c) => [c.id_categoria, c.rol_efectivo]));
    return this.productos()
      .map((p) => ({ ...p, rol: rolPorCategoria.get(p.id_categoria) ?? null }))
      .filter((p) => p.rol !== null) as (ProductoAdmin & { rol: RolOutfit })[];
  });
  protected readonly sinRoles = computed(() => this.categorias().every((c) => !c.rol_efectivo));

  ngOnInit(): void {
    forkJoin({
      categorias: this.servicio.categorias(),
      looks: this.servicio.looksCurados(),
      productos: this.http.get<ProductoAdmin[]>('/api/v1/admin/productos', {
        params: new HttpParams().set('activo', true).set('limite', 100),
      }),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (r) => {
          this.categorias.set(r.categorias);
          this.looks.set(r.looks);
          this.productos.set(r.productos);
          this.cargando.set(false);
        },
        error: (e: unknown) => {
          this.error.set(mensaje(e));
          this.cargando.set(false);
        },
      });
  }

  protected cambiarRol(c: CategoriaRol, evento: Event): void {
    const valor = (evento.target as HTMLSelectElement).value as RolOutfit | '';
    this.servicio
      .cambiarRol(c.id_categoria, valor || null)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        // Las subcategorías heredan: se recarga la lista para ver su rol efectivo.
        next: () => this.servicio.categorias().subscribe((cs) => this.categorias.set(cs)),
        error: (e: unknown) => this.error.set(mensaje(e)),
      });
  }

  protected nuevo(): void {
    this.editando.set(0);
    this.nombre.set('');
    this.activo.set(true);
    this.seleccion.set([]);
    this.mensaje.set(null);
    this.error.set(null);
  }

  protected editar(look: LookCurado): void {
    this.editando.set(look.id_look);
    this.nombre.set(look.nombre);
    this.activo.set(look.activo);
    this.seleccion.set(look.prendas.map((p) => p.id_producto));
    this.mensaje.set(null);
    this.error.set(null);
  }

  protected alternar(idProducto: number): void {
    this.seleccion.update((s) => (s.includes(idProducto) ? s.filter((i) => i !== idProducto) : [...s, idProducto]));
  }

  protected guardar(): void {
    const id = this.editando();
    if (id === null) return;
    this.error.set(null);
    this.servicio
      .guardarLook({ nombre: this.nombre().trim(), activo: this.activo(), ids_producto: this.seleccion() }, id || undefined)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (look) => {
          this.looks.update((l) => [...l.filter((x) => x.id_look !== look.id_look), look]);
          this.editando.set(null);
          this.mensaje.set(`Look «${look.nombre}» guardado.`);
        },
        error: (e: unknown) => this.error.set(mensaje(e)),
      });
  }

  protected borrar(look: LookCurado): void {
    this.servicio
      .borrarLook(look.id_look)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.looks.update((l) => l.filter((x) => x.id_look !== look.id_look));
          this.mensaje.set('Look borrado.');
        },
        error: (e: unknown) => this.error.set(mensaje(e)),
      });
  }
}
