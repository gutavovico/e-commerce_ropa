"""Acceso a datos de CU-I01. Todas las consultas corren bajo la RLS de la empresa del contexto."""

from typing import Dict, List, Optional, Sequence, Tuple

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from modules.catalogo.modelos import (
    AtributosVisualesProductoORM,
    InventarioSucursalORM,
    ProductoORM,
    SucursalORM,
    VarianteProductoORM,
)

A = AtributosVisualesProductoORM


def _vigente():
    """Condición de prenda indexada con su imagen vigente (AC-12)."""
    return and_(A.estado == "indexado", A.imagen_url_indexada == ProductoORM.imagen_url)


def _necesita_indexar(incluir_fallidas: bool):
    """Sin fila, o con una imagen distinta de la vigente (AC-12). Una fila fallida con la misma imagen
    solo se reintenta si se pide expresamente: si no, una URL rota haría el lote infinito."""
    condiciones = [A.id_atributos.is_(None), A.imagen_url_indexada.is_distinct_from(ProductoORM.imagen_url)]
    if incluir_fallidas:
        condiciones.append(A.estado == "fallido")
    return or_(*condiciones)


class BusquedaVisualRepositorio:
    @staticmethod
    def prendas_indexadas(db: Session) -> List[Tuple[ProductoORM, AtributosVisualesProductoORM]]:
        """Prendas activas con atributos vigentes, para puntuar."""
        stmt = (
            select(ProductoORM, A)
            .join(A, A.id_producto == ProductoORM.id_producto)
            .where(ProductoORM.activo.is_(True), _vigente())
        )
        return [(p, a) for p, a in db.execute(stmt).all()]

    @staticmethod
    def stock_por_sucursal(db: Session, ids_producto: Sequence[int]) -> Dict[int, List[Tuple[int, str, int]]]:
        """Stock disponible por prenda y sucursal activa, sumando variantes activas y temporadas."""
        if not ids_producto:
            return {}
        stmt = (
            select(
                VarianteProductoORM.id_producto,
                SucursalORM.id_sucursal,
                SucursalORM.nombre,
                func.sum(InventarioSucursalORM.cantidad_disponible),
            )
            .join(VarianteProductoORM, VarianteProductoORM.id_variante == InventarioSucursalORM.id_variante)
            .join(SucursalORM, SucursalORM.id_sucursal == InventarioSucursalORM.id_sucursal)
            .where(
                VarianteProductoORM.id_producto.in_(list(ids_producto)),
                VarianteProductoORM.activo.is_(True),
                SucursalORM.activa.is_(True),
            )
            .group_by(VarianteProductoORM.id_producto, SucursalORM.id_sucursal, SucursalORM.nombre)
            .order_by(SucursalORM.id_sucursal)
        )
        stock: Dict[int, List[Tuple[int, str, int]]] = {}
        for id_producto, id_sucursal, nombre, cantidad in db.execute(stmt).all():
            stock.setdefault(id_producto, []).append((id_sucursal, nombre, int(cantidad or 0)))
        return stock


class IndiceVisualRepositorio:
    @staticmethod
    def pendientes(db: Session, limite: int, incluir_fallidas: bool = False) -> List[Tuple[ProductoORM, Optional[AtributosVisualesProductoORM]]]:
        """Prendas activas con imagen que necesitan indexarse (`_necesita_indexar`)."""
        stmt = (
            select(ProductoORM, A)
            .outerjoin(A, A.id_producto == ProductoORM.id_producto)
            .where(
                ProductoORM.activo.is_(True),
                ProductoORM.imagen_url.is_not(None),
                ProductoORM.imagen_url != "",
                _necesita_indexar(incluir_fallidas),
            )
            .order_by(ProductoORM.id_producto)
            .limit(limite)
        )
        return [(p, a) for p, a in db.execute(stmt).all()]

    @staticmethod
    def contar_pendientes(db: Session, incluir_fallidas: bool = False) -> int:
        stmt = (
            select(func.count())
            .select_from(ProductoORM)
            .outerjoin(A, A.id_producto == ProductoORM.id_producto)
            .where(
                ProductoORM.activo.is_(True),
                ProductoORM.imagen_url.is_not(None),
                ProductoORM.imagen_url != "",
                _necesita_indexar(incluir_fallidas),
            )
        )
        return int(db.execute(stmt).scalar_one())

    @staticmethod
    def listar(db: Session) -> List[Tuple[ProductoORM, Optional[AtributosVisualesProductoORM]]]:
        stmt = (
            select(ProductoORM, A)
            .outerjoin(A, A.id_producto == ProductoORM.id_producto)
            .where(ProductoORM.activo.is_(True))
            .order_by(ProductoORM.id_producto)
        )
        return [(p, a) for p, a in db.execute(stmt).all()]

    @staticmethod
    def producto_activo(db: Session, id_producto: int) -> Optional[ProductoORM]:
        return db.execute(
            select(ProductoORM).where(ProductoORM.id_producto == id_producto, ProductoORM.activo.is_(True))
        ).scalar_one_or_none()

    @staticmethod
    def atributos_de(db: Session, id_producto: int) -> Optional[AtributosVisualesProductoORM]:
        return db.execute(select(A).where(A.id_producto == id_producto)).scalar_one_or_none()
