"""Acceso a datos de CU-I05. Todo bajo la RLS de la empresa del contexto."""

from collections import defaultdict
from typing import Dict, List, Optional, Sequence

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from modules.catalogo.modelos import ListaDeseoORM, ProductoORM, TallaORM

S = "fashionstore"


class ListaDeseosRepositorio:
    @staticmethod
    def de_cliente(db: Session, id_cliente: int) -> List[ListaDeseoORM]:
        return list(db.execute(
            select(ListaDeseoORM).where(ListaDeseoORM.id_cliente == id_cliente).order_by(ListaDeseoORM.creado_en.desc())
        ).scalars())

    @staticmethod
    def elemento(db: Session, id_cliente: int, id_producto: int) -> Optional[ListaDeseoORM]:
        return db.execute(select(ListaDeseoORM).where(
            ListaDeseoORM.id_cliente == id_cliente, ListaDeseoORM.id_producto == id_producto
        )).scalar_one_or_none()

    @staticmethod
    def todos(db: Session) -> List[ListaDeseoORM]:
        """Para la revisión periódica: todas las filas de la empresa, bloqueadas (dos revisiones no se pisan)."""
        return list(db.execute(
            select(ListaDeseoORM).order_by(ListaDeseoORM.id_deseo).with_for_update(skip_locked=True)
        ).scalars())

    @staticmethod
    def quitar(db: Session, id_cliente: int, id_producto: int) -> None:
        db.execute(delete(ListaDeseoORM).where(
            ListaDeseoORM.id_cliente == id_cliente, ListaDeseoORM.id_producto == id_producto
        ))

    @staticmethod
    def productos(db: Session, ids: Sequence[int]) -> Dict[int, ProductoORM]:
        if not ids:
            return {}
        return {p.id_producto: p for p in db.execute(
            select(ProductoORM).where(ProductoORM.id_producto.in_(list(ids)))
        ).scalars()}

    @staticmethod
    def tallas(db: Session, ids: Sequence[int]) -> Dict[int, str]:
        ids = [i for i in ids if i is not None]
        if not ids:
            return {}
        return {t.id_talla: t.codigo for t in db.execute(select(TallaORM).where(TallaORM.id_talla.in_(ids))).scalars()}

    @staticmethod
    def stock_por_talla(db: Session, ids: Sequence[int]) -> Dict[int, Dict[Optional[int], int]]:
        """Unidades disponibles por prenda y talla, en variantes activas y sucursales activas.

        Toda prenda pedida aparece (vacía si no tiene filas): «sin stock» es un dato, no una ausencia."""
        resultado: Dict[int, Dict[Optional[int], int]] = defaultdict(dict)
        for i in ids:
            resultado[i] = {}
        if not ids:
            return resultado
        filas = db.execute(text(f"""
            SELECT v.id_producto, v.id_talla, COALESCE(SUM(i.cantidad_disponible), 0) AS unidades
              FROM {S}.variantes_producto v
              JOIN {S}.inventario_sucursal i ON i.id_variante = v.id_variante
              JOIN {S}.sucursales s ON s.id_sucursal = i.id_sucursal AND s.activa
             WHERE v.activo AND v.id_producto = ANY(:ids)
             GROUP BY v.id_producto, v.id_talla
        """), {"ids": list(ids)}).all()
        for f in filas:
            resultado[int(f.id_producto)][f.id_talla] = int(f.unidades)
        return resultado

    @staticmethod
    def tallas_de_producto(db: Session, id_producto: int) -> set:
        return set(db.execute(text(
            f"SELECT DISTINCT id_talla FROM {S}.variantes_producto WHERE id_producto = :p AND activo AND id_talla IS NOT NULL"
        ), {"p": id_producto}).scalars())

    # --- R9 · Promociones con cupón (SQL de solo lectura sobre CU27) -------------------------------------

    @staticmethod
    def promociones_con_cupon(db: Session) -> list:
        """Activas, vigentes ahora, con cupón y con usos disponibles: las únicas que se canjean al pagar."""
        return list(db.execute(text(f"""
            SELECT id_promocion, nombre, codigo_cupon, tipo_descuento, valor_descuento, fecha_fin,
                   alcance, id_categoria, id_producto
              FROM {S}.promociones
             WHERE estado_activo
               AND now() BETWEEN fecha_inicio AND fecha_fin
               AND NULLIF(btrim(codigo_cupon), '') IS NOT NULL
               AND (limite_usos IS NULL OR usos_actuales < limite_usos)
             ORDER BY id_promocion
        """)).mappings())

    @staticmethod
    def categorias_padre(db: Session) -> Dict[int, Optional[int]]:
        return dict(db.execute(text(f"SELECT id_categoria, id_categoria_padre FROM {S}.categorias")).all())
