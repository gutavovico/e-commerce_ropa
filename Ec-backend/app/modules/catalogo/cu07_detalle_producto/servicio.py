"""Servicio de dominio para CU07: Detalle de Producto y CU08: Variantes.

Pulido 1: la ficha solo lleva datos de la base. Se quitaron la valoración, la composición y el origen deducidos del
nombre, las cuotas de un medio de pago inexistente, el SKU base fabricado, la galería de recortes con rótulos
inventados y los valores de relleno de las variantes.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, List

from sqlalchemy.orm import Session

from core.errors import NotFoundError
from modules.catalogo.cu07_detalle_producto.esquemas import (
    ColorResumenOut,
    GaleriaTomaOut,
    PrendaComplementariaOut,
    ProductoDetalleOut,
    TallaResumenOut,
    VarianteDetalleOut,
)
from modules.catalogo.cu07_detalle_producto.repositorio import ProductoDetalleRepositorio
from modules.catalogo.presentacion_real import etiqueta_de, linea_de

CENTAVOS = Decimal("0.01")


def _con_descuento(precio: Decimal, porcentaje: int | None) -> Decimal:
    if not porcentaje:
        return precio
    descuento = (precio * Decimal(porcentaje) / Decimal(100)).quantize(CENTAVOS, rounding=ROUND_HALF_UP)
    return (precio - descuento).quantize(CENTAVOS, rounding=ROUND_HALF_UP)


class ProductoDetalleServicio:
    """Ficha de la prenda, sus variantes y stock."""

    @staticmethod
    def consultar_detalle_producto(db: Session, id_producto: int) -> ProductoDetalleOut:
        producto = ProductoDetalleRepositorio.obtener_producto_con_variantes(db, id_producto)
        if not producto:
            raise NotFoundError(
                f"La prenda solicitada con identificador #{id_producto} no existe o se encuentra archivada.",
                code="PRODUCTO_NO_ENCONTRADO",
            )

        # 1. Precio y promoción de catálogo (la de mayor porcentaje, como CU05)
        precio_base = Decimal(producto.precio_base)
        promocion = ProductoDetalleRepositorio.obtener_promocion_activa(db, id_producto)
        pct = getattr(promocion, "porcentaje_descuento", None) if promocion else None
        porcentaje = int(pct) if pct is not None and Decimal(pct) > 0 else None
        precio_final = _con_descuento(precio_base, porcentaje)
        descuento_monto = (precio_base - precio_final).quantize(CENTAVOS)

        # 2. Variantes, tallas y colores reales
        variantes_out: List[VarianteDetalleOut] = []
        colores: Dict[int, ColorResumenOut] = {}
        tallas: Dict[int, TallaResumenOut] = {}
        stock_prenda = 0

        for var in producto.variantes or []:
            stock_var = sum(max(0, inv.cantidad_disponible or 0) for inv in (var.inventarios or []))
            stock_prenda += stock_var
            tiene_stock = stock_var > 0
            precio_extra = Decimal(var.precio_extra or 0)
            precio_var = _con_descuento(precio_base + precio_extra, porcentaje)
            talla, color = var.talla, var.color

            variantes_out.append(VarianteDetalleOut(
                id_variante=var.id_variante,
                id_producto=producto.id_producto,
                id_talla=talla.id_talla,
                talla_codigo=talla.codigo,
                talla_orden=int(talla.orden or 0),
                id_color=color.id_color,
                color_nombre=color.nombre,
                color_hex=color.codigo_hex,
                sku=var.sku,
                precio_extra=precio_extra,
                precio_final_variante=precio_var,
                precio_final=precio_var,
                stock_total_disponible=stock_var,
                tiene_stock=tiene_stock,
                imagen_url=producto.imagen_url,
            ))

            if color.id_color not in colores:
                colores[color.id_color] = ColorResumenOut(
                    id_color=color.id_color, nombre=color.nombre, codigo_hex=color.codigo_hex,
                    disponible=tiene_stock, imagen_url=producto.imagen_url,
                )
            elif tiene_stock:
                colores[color.id_color].disponible = True

            if talla.id_talla not in tallas:
                tallas[talla.id_talla] = TallaResumenOut(
                    id_talla=talla.id_talla, codigo=talla.codigo, orden=int(talla.orden or 0),
                    disponible=tiene_stock, stock_total=stock_var,
                )
            else:
                tallas[talla.id_talla].stock_total += stock_var
                tallas[talla.id_talla].disponible = tallas[talla.id_talla].disponible or tiene_stock

        # 3. Prendas complementarias (con su colección o categoría reales)
        piezas_look = [
            PrendaComplementariaOut(
                id_producto=comp.id_producto,
                nombre=comp.nombre,
                subtitulo_atelier=linea_de(comp),
                categoria=comp.categoria.nombre if comp.categoria else None,
                precio_base=comp.precio_base,
                precio_final=comp.precio_base,
                imagen_url=comp.imagen_url,
            )
            for comp in ProductoDetalleRepositorio.obtener_prendas_complementarias(db, producto.id_producto, limite=3)
        ]

        return ProductoDetalleOut(
            id_producto=producto.id_producto,
            nombre=producto.nombre,
            descripcion=producto.descripcion or None,
            precio_base=precio_base,
            precio_final=precio_final,
            tiene_descuento=porcentaje is not None,
            descuento_monto=descuento_monto,
            porcentaje_descuento=porcentaje,
            subtitulo_atelier=linea_de(producto),
            # Sin variantes no hay stock que medir: no se rotula «agotada» lo que nunca tuvo existencias.
            etiqueta_badge=etiqueta_de(porcentaje, stock_prenda if producto.variantes else None),
            categoria_id=producto.id_categoria,
            categoria_nombre=producto.categoria.nombre if producto.categoria else "",
            coleccion_id=producto.id_coleccion,
            coleccion_nombre=producto.coleccion.nombre if producto.coleccion else None,
            imagen_principal=producto.imagen_url or None,
            galeria=[GaleriaTomaOut(url=producto.imagen_url, orden=1)] if producto.imagen_url else [],
            modelo_ar_url=producto.modelo_ar_url or None,
            colores_disponibles=list(colores.values()),
            tallas_disponibles=sorted(tallas.values(), key=lambda t: t.orden),
            variantes=variantes_out,
            piezas_look_complementario=piezas_look,
            # CU-I05: clientes que la tienen en su lista de deseos
            total_guardados=ProductoDetalleRepositorio.contar_guardados(db, id_producto),
        )
