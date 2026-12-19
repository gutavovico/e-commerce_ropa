"""Rótulos de prenda derivados solo de datos reales (pulido 1, regla «cero datos inventados»).

- `linea_de`: subtítulo = colección real o, si no tiene, su categoría (R-A).
- `etiqueta_de`: «−N %» con promoción, «ÚLTIMAS UNIDADES» con 1–5 unidades, «AGOTADA» sin stock; si no, None (R-B).
"""

from typing import Any, Optional

UMBRAL_ULTIMAS_UNIDADES = 5


def linea_de(producto: Any) -> Optional[str]:
    coleccion = getattr(producto, "coleccion", None)
    nombre = getattr(coleccion, "nombre", None) if coleccion is not None else None
    if not nombre:
        categoria = getattr(producto, "categoria", None)
        nombre = getattr(categoria, "nombre", None) if categoria is not None else None
    return str(nombre).upper() if nombre else None


def etiqueta_de(porcentaje_descuento: Optional[int], stock_total: Optional[int]) -> Optional[str]:
    if porcentaje_descuento and porcentaje_descuento > 0:
        return f"−{int(porcentaje_descuento)} %"
    if stock_total is None:
        return None
    if stock_total <= 0:
        return "AGOTADA"
    if stock_total <= UMBRAL_ULTIMAS_UNIDADES:
        return "ÚLTIMAS UNIDADES"
    return None
