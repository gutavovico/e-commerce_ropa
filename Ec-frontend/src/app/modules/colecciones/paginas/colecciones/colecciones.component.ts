import { TenantService } from '../../../../core/tenant/tenant.service';
import { MarcaTiendaComponent } from '../../../../core/tenant/marca-tienda.component';
import { RutaPortalPipe } from '../../../../core/tenant/ruta-portal.pipe';
import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  inject,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { ColeccionesService } from '../../servicios/colecciones.service';
import { ColeccionResumen, ProductoColeccionItem } from '../../modelos/colecciones.modelos';
import { ImportePipe } from '../../../../core/tenant/moneda';
import { ImagenPrendaComponent } from '../../../../core/ui/imagen-prenda.component';

@Component({
  selector: 'app-colecciones',
  standalone: true,
  imports: [ImagenPrendaComponent, ImportePipe, MarcaTiendaComponent, RutaPortalPipe, CommonModule, RouterLink],
  templateUrl: './colecciones.component.html',
  styleUrls: ['./colecciones.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ColeccionesComponent implements OnInit {
  protected readonly coleccionesService = inject(ColeccionesService);
  private readonly router = inject(Router);
  private readonly portal = inject(TenantService);

  // Signals reactivas del servicio
  protected readonly cargando = this.coleccionesService.cargando;
  protected readonly coleccionDestacada = this.coleccionesService.coleccionDestacada;
  protected readonly otrasColecciones = this.coleccionesService.otrasColecciones;
  protected readonly temporadaActivaNombre = this.coleccionesService.temporadaActivaNombre;
  protected readonly totalColecciones = this.coleccionesService.totalColecciones;
  protected readonly error = this.coleccionesService.error;

  ngOnInit(): void {
    this.coleccionesService.cargarColeccionesActivas().subscribe();
  }

  protected irAColeccion(col: ColeccionResumen): void {
    this.router.navigate(this.portal.ruta(['/colecciones', col.id_coleccion]));
  }

  protected irACatalogo(producto: ProductoColeccionItem): void {
    this.router.navigate(this.portal.ruta(['/productos', producto.id_producto]));
  }

  protected reintentar(): void {
    this.coleccionesService.cargarColeccionesActivas().subscribe();
  }
}
