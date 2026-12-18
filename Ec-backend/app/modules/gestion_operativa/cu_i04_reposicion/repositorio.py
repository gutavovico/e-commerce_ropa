"""Acceso a datos de CU-I04. Solo lectura y bajo la RLS de la empresa del contexto.

Las ventas (`comercial`) y las predicciones de ML se leen con SQL de solo lectura, sin sus modelos.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.orm import Session

S = "fashionstore"


@dataclass(frozen=True)
class FilaInventario:
    id_sucursal: int
    sucursal: str
    id_variante: int
    id_producto: int
    sku: str
    producto: str
    talla: Optional[str]
    color: Optional[str]
    id_temporada: int
    disponible: int
    stock_minimo: int


class ReposicionRepositorio:
    @staticmethod
    def inventario(db: Session) -> List[FilaInventario]:
        """Filas de inventario de sucursales activas y variantes y prendas activas."""
        filas = db.execute(text(f"""
            SELECT i.id_sucursal, s.nombre AS sucursal, i.id_variante, v.id_producto, v.sku,
                   p.nombre AS producto, t.codigo AS talla, c.nombre AS color, i.id_temporada,
                   i.cantidad_disponible AS disponible, i.stock_minimo
              FROM {S}.inventario_sucursal i
              JOIN {S}.sucursales s ON s.id_sucursal = i.id_sucursal AND s.activa
              JOIN {S}.variantes_producto v ON v.id_variante = i.id_variante AND v.activo
              JOIN {S}.productos p ON p.id_producto = v.id_producto AND p.activo
              LEFT JOIN {S}.tallas t ON t.id_talla = v.id_talla
              LEFT JOIN {S}.colores c ON c.id_color = v.id_color
             ORDER BY i.id_sucursal, i.id_variante, i.id_temporada
        """)).all()
        return [FilaInventario(**f._mapping) for f in filas]

    @staticmethod
    def vendidas(db: Session, ventana: int) -> Dict[Tuple[int, int], int]:
        """Unidades vendidas (ventas pagadas) por (sucursal, variante) en los últimos `ventana` días."""
        filas = db.execute(text(f"""
            SELECT COALESCE(d.id_sucursal, v.id_sucursal) AS id_sucursal, d.id_variante,
                   SUM(d.cantidad) AS unidades
              FROM {S}.venta_detalle d
              JOIN {S}.ventas v ON v.id_venta = d.id_venta
             WHERE CAST(v.estado AS VARCHAR) = 'pagada'
               AND v.fecha_venta >= now() - make_interval(days => :ventana)
               AND COALESCE(d.id_sucursal, v.id_sucursal) IS NOT NULL
             GROUP BY 1, 2
        """), {"ventana": ventana}).all()
        return {(int(f.id_sucursal), int(f.id_variante)): int(f.unidades) for f in filas}

    @staticmethod
    def predicciones(db: Session) -> Dict[Tuple[int, int], Tuple[int, str]]:
        """Última predicción del modelo de ML activo por (sucursal, prenda): (demanda, periodo)."""
        filas = db.execute(text(f"""
            SELECT DISTINCT ON (pr.id_sucursal, pr.id_producto)
                   pr.id_sucursal, pr.id_producto, pr.demanda_esperada, pr.periodo
              FROM {S}.predicciones_ml pr
              JOIN {S}.modelos_ml m ON m.id_modelo = pr.id_modelo AND m.activo
             WHERE pr.id_sucursal IS NOT NULL AND pr.demanda_esperada IS NOT NULL
             ORDER BY pr.id_sucursal, pr.id_producto, pr.creado_en DESC, pr.id_prediccion DESC
        """)).all()
        return {
            (int(f.id_sucursal), int(f.id_producto)): (int(f.demanda_esperada), str(f.periodo or ""))
            for f in filas
        }
