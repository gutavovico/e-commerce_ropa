"""Acceso a datos de CU-I03. Todo bajo la RLS de la empresa del contexto.

Las ventas pertenecen a `comercial`: las compras conjuntas se leen con SQL de solo lectura (plan D5).
"""

from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload

from modules.catalogo.cu_i01_busqueda_visual.repositorio import BusquedaVisualRepositorio
from modules.catalogo.modelos import (
    AtributosVisualesProductoORM,
    CategoriaORM,
    ColorORM,
    LookORM,
    ProductoORM,
    TallaORM,
    VarianteProductoORM,
)

S = "fashionstore"


class OutfitsRepositorio:
    @staticmethod
    def categorias(db: Session) -> List[CategoriaORM]:
        return list(db.execute(select(CategoriaORM).order_by(CategoriaORM.nombre)).scalars())

    @staticmethod
    def categoria(db: Session, id_categoria: int) -> Optional[CategoriaORM]:
        return db.get(CategoriaORM, id_categoria)

    @staticmethod
    def productos_activos(db: Session, ids: Optional[Sequence[int]] = None) -> List[ProductoORM]:
        stmt = select(ProductoORM).where(ProductoORM.activo.is_(True))
        if ids is not None:
            stmt = stmt.where(ProductoORM.id_producto.in_(list(ids)))
        return list(db.execute(stmt.order_by(ProductoORM.id_producto)).scalars())

    @staticmethod
    def con_stock(db: Session, ids: Sequence[int]) -> set:
        """Prendas con al menos una unidad disponible en alguna sucursal activa (O4)."""
        stock = BusquedaVisualRepositorio.stock_por_sucursal(db, ids)
        return {i for i, filas in stock.items() if any(c > 0 for _, _, c in filas)}

    @staticmethod
    def atributos_vigentes(db: Session) -> Dict[int, Tuple[Optional[str], Optional[str]]]:
        """Color dominante y estampado de las prendas indexadas con su imagen vigente (CU-I01)."""
        A = AtributosVisualesProductoORM
        filas = db.execute(
            select(A.id_producto, A.color_dominante, A.estampado)
            .join(ProductoORM, ProductoORM.id_producto == A.id_producto)
            .where(A.estado == "indexado", A.imagen_url_indexada == ProductoORM.imagen_url)
        ).all()
        return {int(f.id_producto): (f.color_dominante, f.estampado) for f in filas}

    @staticmethod
    def compras_conjuntas(db: Session, ids: Sequence[int]) -> Dict[FrozenSet[int], int]:
        """Ventas pagadas en que coinciden dos prendas, para los pares dentro de `ids`."""
        if not ids:
            return {}
        filas = db.execute(text(f"""
            WITH lineas AS (
                SELECT DISTINCT vd.id_venta, vp.id_producto
                  FROM {S}.venta_detalle vd
                  JOIN {S}.ventas ve ON ve.id_venta = vd.id_venta
                  JOIN {S}.variantes_producto vp ON vp.id_variante = vd.id_variante
                 WHERE CAST(ve.estado AS VARCHAR) = 'pagada' AND vp.id_producto = ANY(:ids)
            )
            SELECT a.id_producto AS a, b.id_producto AS b, count(*) AS n
              FROM lineas a JOIN lineas b ON a.id_venta = b.id_venta AND a.id_producto < b.id_producto
             GROUP BY a.id_producto, b.id_producto
        """), {"ids": list(ids)}).all()
        return {frozenset({int(f.a), int(f.b)}): int(f.n) for f in filas}

    @staticmethod
    def variantes(db: Session, ids: Sequence[int]) -> Dict[int, List[Tuple[int, int, str, str]]]:
        """Variantes activas: (id_variante, id_talla, talla, color) por prenda."""
        filas = db.execute(
            select(VarianteProductoORM.id_producto, VarianteProductoORM.id_variante, TallaORM.id_talla,
                   TallaORM.codigo, ColorORM.nombre)
            .join(TallaORM, TallaORM.id_talla == VarianteProductoORM.id_talla)
            .join(ColorORM, ColorORM.id_color == VarianteProductoORM.id_color)
            .where(VarianteProductoORM.id_producto.in_(list(ids)), VarianteProductoORM.activo.is_(True))
            .order_by(TallaORM.orden, ColorORM.nombre)
        ).all()
        resultado: Dict[int, List[Tuple[int, int, str, str]]] = {}
        for f in filas:
            resultado.setdefault(int(f[0]), []).append((int(f[1]), int(f[2]), str(f[3]), str(f[4])))
        return resultado

    @staticmethod
    def variantes_con_stock(db: Session, ids_variante: Sequence[int]) -> set:
        if not ids_variante:
            return set()
        filas = db.execute(text(f"""
            SELECT DISTINCT i.id_variante FROM {S}.inventario_sucursal i
              JOIN {S}.sucursales s ON s.id_sucursal = i.id_sucursal
             WHERE i.id_variante = ANY(:v) AND i.cantidad_disponible > 0 AND s.activa
        """), {"v": list(ids_variante)}).scalars()
        return {int(v) for v in filas}

    # --- Looks curados -------------------------------------------------------------------------------

    @staticmethod
    def looks(db: Session, solo_activos: bool = False) -> List[LookORM]:
        stmt = select(LookORM).options(selectinload(LookORM.prendas)).order_by(LookORM.nombre)
        if solo_activos:
            stmt = stmt.where(LookORM.activo.is_(True))
        return list(db.execute(stmt).scalars())

    @staticmethod
    def look(db: Session, id_look: int) -> Optional[LookORM]:
        return db.execute(
            select(LookORM).options(selectinload(LookORM.prendas)).where(LookORM.id_look == id_look)
        ).scalar_one_or_none()

    @staticmethod
    def look_por_nombre(db: Session, nombre: str) -> Optional[LookORM]:
        return db.execute(select(LookORM).where(LookORM.nombre == nombre)).scalar_one_or_none()
