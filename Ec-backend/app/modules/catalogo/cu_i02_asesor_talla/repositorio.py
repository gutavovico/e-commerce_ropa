"""Acceso a datos de CU-I02.

Ventas, cambios de prenda y clientes pertenecen a otros paquetes (`comercial`, `compras_pagos`,
`autenticacion_seguridad`): se leen con SQL de **solo lectura** y parametrizado, sin importar sus modelos
(plan D1). Todo corre bajo la RLS de la empresa del contexto, así que ventas y cambios son solo de ella.
"""

from typing import Dict, List, Optional, Tuple

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from modules.catalogo.modelos import (
    CategoriaORM,
    GuiaTallaORM,
    ProductoORM,
    TallaORM,
    VarianteProductoORM,
)

from .motor import CambioTalla, CompraConservada, FilaGuia, Talla

S = "fashionstore"


def _talla(fila) -> Talla:
    return Talla(int(fila.id_talla), str(fila.codigo), int(fila.orden))


class AsesorTallaRepositorio:
    @staticmethod
    def producto(db: Session, id_producto: int) -> Optional[Tuple[ProductoORM, CategoriaORM]]:
        fila = db.execute(
            select(ProductoORM, CategoriaORM)
            .join(CategoriaORM, CategoriaORM.id_categoria == ProductoORM.id_categoria)
            .where(ProductoORM.id_producto == id_producto, ProductoORM.activo.is_(True))
        ).first()
        return (fila[0], fila[1]) if fila else None

    @staticmethod
    def tallas_activas(db: Session, id_producto: int) -> List[Talla]:
        filas = db.execute(
            select(TallaORM.id_talla, TallaORM.codigo, TallaORM.orden)
            .join(VarianteProductoORM, VarianteProductoORM.id_talla == TallaORM.id_talla)
            .where(VarianteProductoORM.id_producto == id_producto, VarianteProductoORM.activo.is_(True))
            .distinct()
        ).all()
        return [_talla(f) for f in filas]

    @staticmethod
    def categoria(db: Session, id_categoria: int) -> Optional[CategoriaORM]:
        return db.get(CategoriaORM, id_categoria)

    @staticmethod
    def filas_guia(db: Session, id_categoria: int) -> List[Tuple[GuiaTallaORM, Talla]]:
        filas = db.execute(
            select(GuiaTallaORM, TallaORM.id_talla, TallaORM.codigo, TallaORM.orden)
            .join(TallaORM, TallaORM.id_talla == GuiaTallaORM.id_talla)
            .where(GuiaTallaORM.id_categoria == id_categoria)
            .order_by(TallaORM.orden)
        ).all()
        return [(f[0], _talla(f)) for f in filas]

    @staticmethod
    def categorias_con_guia(db: Session) -> List[CategoriaORM]:
        ids = select(GuiaTallaORM.id_categoria).distinct()
        return list(db.execute(
            select(CategoriaORM).where(CategoriaORM.id_categoria.in_(ids)).order_by(CategoriaORM.nombre)
        ).scalars())

    @staticmethod
    def reemplazar_guia(db: Session, id_categoria: int, filas: List[Dict]) -> None:
        db.execute(delete(GuiaTallaORM).where(GuiaTallaORM.id_categoria == id_categoria))
        for fila in filas:
            db.add(GuiaTallaORM(id_categoria=id_categoria, **fila))
        db.flush()

    @staticmethod
    def borrar_guia(db: Session, id_categoria: int) -> int:
        return db.execute(delete(GuiaTallaORM).where(GuiaTallaORM.id_categoria == id_categoria)).rowcount

    @staticmethod
    def tallas_por_id(db: Session, ids: List[int]) -> Dict[int, Talla]:
        filas = db.execute(
            select(TallaORM.id_talla, TallaORM.codigo, TallaORM.orden).where(TallaORM.id_talla.in_(ids))
        ).all()
        return {int(f.id_talla): _talla(f) for f in filas}

    # --- Lectura de otros paquetes (SQL de solo lectura) ------------------------------------------

    @staticmethod
    def datos_cliente(db: Session, id_cliente: int) -> Tuple[Dict[str, Optional[int]], Optional[str]]:
        """Medidas y talla preferida del cliente (tabla global `clientes`)."""
        fila = db.execute(text(
            f"SELECT busto_cm, cintura_cm, cadera_cm, talla_preferida FROM {S}.clientes WHERE id_cliente = :c"
        ), {"c": id_cliente}).first()
        if fila is None:
            return {}, None
        return {"busto": fila.busto_cm, "cintura": fila.cintura_cm, "cadera": fila.cadera_cm}, fila.talla_preferida

    @staticmethod
    def compras_conservadas(db: Session, id_cliente: int, id_categoria: int) -> List[CompraConservada]:
        """Líneas de ventas pagadas del cliente en la categoría que no devolvió en un cambio, más las prendas
        nuevas que recibió en sus cambios. Más reciente = mayor `orden_reciente`."""
        filas = db.execute(text(f"""
            SELECT t.id_talla, t.codigo, t.orden, ve.fecha_venta AS fecha
              FROM {S}.ventas ve
              JOIN {S}.venta_detalle vd ON vd.id_venta = ve.id_venta
              JOIN {S}.variantes_producto vp ON vp.id_variante = vd.id_variante
              JOIN {S}.productos p ON p.id_producto = vp.id_producto
              JOIN {S}.tallas t ON t.id_talla = vp.id_talla
             WHERE ve.id_cliente = :c AND CAST(ve.estado AS VARCHAR) = 'pagada' AND p.id_categoria = :cat
               AND NOT EXISTS (SELECT 1 FROM {S}.cambio_prenda_detalle d
                                WHERE d.id_venta_detalle = vd.id_venta_detalle AND d.tipo = 'devuelta')
            UNION ALL
            SELECT t.id_talla, t.codigo, t.orden, c.creado_en AS fecha
              FROM {S}.cambios_prenda c
              JOIN {S}.ventas ve ON ve.id_venta = c.id_venta
              JOIN {S}.cambio_prenda_detalle d ON d.id_cambio = c.id_cambio AND d.tipo = 'nueva'
              JOIN {S}.variantes_producto vp ON vp.id_variante = d.id_variante
              JOIN {S}.productos p ON p.id_producto = vp.id_producto
              JOIN {S}.tallas t ON t.id_talla = vp.id_talla
             WHERE ve.id_cliente = :c AND p.id_categoria = :cat
             ORDER BY fecha
        """), {"c": id_cliente, "cat": id_categoria}).all()
        return [CompraConservada(_talla(f), i) for i, f in enumerate(filas)]

    @staticmethod
    def cambios_de_talla(db: Session, id_producto: Optional[int] = None) -> List[Tuple[int, str, CambioTalla]]:
        """Pares devuelta → nueva de la **misma prenda** dentro de un cambio: (id_producto, nombre, cambio)."""
        filtro = "AND pd.id_producto = :p" if id_producto is not None else ""
        filas = db.execute(text(f"""
            SELECT pd.id_producto, pd.nombre,
                   td.id_talla AS d_id, td.codigo AS d_codigo, td.orden AS d_orden,
                   tn.id_talla AS n_id, tn.codigo AS n_codigo, tn.orden AS n_orden
              FROM {S}.cambio_prenda_detalle dd
              JOIN {S}.cambio_prenda_detalle dn ON dn.id_cambio = dd.id_cambio AND dn.tipo = 'nueva'
              JOIN {S}.variantes_producto vd ON vd.id_variante = dd.id_variante
              JOIN {S}.variantes_producto vn ON vn.id_variante = dn.id_variante
              JOIN {S}.productos pd ON pd.id_producto = vd.id_producto
              JOIN {S}.tallas td ON td.id_talla = vd.id_talla
              JOIN {S}.tallas tn ON tn.id_talla = vn.id_talla
             WHERE dd.tipo = 'devuelta' AND vn.id_producto = vd.id_producto AND vn.id_talla <> vd.id_talla
                   {filtro}
        """), {"p": id_producto} if id_producto is not None else {}).all()
        return [
            (int(f.id_producto), str(f.nombre),
             CambioTalla(Talla(f.d_id, f.d_codigo, f.d_orden), Talla(f.n_id, f.n_codigo, f.n_orden)))
            for f in filas
        ]


def filas_motor(filas: List[Tuple[GuiaTallaORM, Talla]]) -> List[FilaGuia]:
    guia = []
    for orm, talla in filas:
        rangos = {}
        for medida in ("busto", "cintura", "cadera"):
            minimo, maximo = getattr(orm, f"{medida}_min"), getattr(orm, f"{medida}_max")
            if minimo is not None and maximo is not None:
                rangos[medida] = (int(minimo), int(maximo))
        guia.append(FilaGuia(talla, rangos))
    return guia
