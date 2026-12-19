"""Motor puro de CU-I05: decide las alertas de un elemento de la lista de deseos.

Sin base de datos. Recibe el estado guardado (último stock y precio vistos) y el actual, y devuelve qué avisar y el
nuevo estado. El estado se actualiza siempre, se avise o no: así una alerta no se repite cada hora (AC-9) y una
subida de precio no avisa, pero la bajada siguiente sí (AC-5).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Estado:
    con_stock: bool
    precio: Decimal


@dataclass(frozen=True)
class Decision:
    avisar_stock: bool
    avisar_precio: bool
    precio_anterior: Decimal
    nuevo: Estado


def decidir(guardado: Estado, actual: Estado, alertas: bool) -> Decision:
    volvio = not guardado.con_stock and actual.con_stock
    bajo = actual.precio < guardado.precio
    return Decision(
        avisar_stock=alertas and volvio,
        avisar_precio=alertas and bajo,
        precio_anterior=guardado.precio,
        nuevo=actual,
    )


def hay_stock(disponibles_por_talla: dict[int | None, int], id_talla: int | None) -> bool:
    """Con talla deseada, solo cuenta esa talla; sin ella, cualquier variante."""
    if id_talla is None:
        return any(c > 0 for c in disponibles_por_talla.values())
    return disponibles_por_talla.get(id_talla, 0) > 0


# --- R9 · Promociones con cupón -----------------------------------------------------------------------


@dataclass(frozen=True)
class Promocion:
    id_promocion: int
    alcance: str  # global | categoria | producto
    id_categoria: int | None
    id_producto: int | None


def categorias_de(id_categoria: int, padres: dict[int, int | None]) -> set[int]:
    """La categoría de la prenda y todas sus categorías padre (una promoción de «Vestidos» alcanza a sus subcategorías)."""
    vistas: set[int] = set()
    actual: int | None = id_categoria
    while actual is not None and actual not in vistas:
        vistas.add(actual)
        actual = padres.get(actual)
    return vistas


def promociones_aplicables(
    promos: list[Promocion], id_producto: int, id_categoria: int, padres: dict[int, int | None]
) -> list[Promocion]:
    categorias = categorias_de(id_categoria, padres)
    salida = []
    for p in promos:
        alcance = (p.alcance or "global").lower()
        if alcance == "producto" and p.id_producto != id_producto:
            continue
        if alcance == "categoria" and p.id_categoria not in categorias:
            continue
        salida.append(p)
    return salida


def promociones_nuevas(aplicables: list[Promocion], avisadas: list[int] | None) -> list[Promocion]:
    ya = set(avisadas or [])
    return [p for p in aplicables if p.id_promocion not in ya]
