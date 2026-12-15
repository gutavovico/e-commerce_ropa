"""Puntuación de parecido entre la foto y una prenda (CU-I01). Función pura y determinista.

Reglas (`plan.md`):
- Suma el peso de cada atributo igual en ambos lados; un nulo en cualquiera de los dos no suma ni resta.
- `color_dominante` vale la mitad si el dominante de uno está entre los secundarios del otro.
- Si `tipo_prenda` es conocido en ambos lados y difiere, la puntuación se limita a 39 (por debajo del
  mínimo de 40): una falda roja nunca aparece como un vestido rojo.
"""

from typing import Any, Dict, List, Mapping, Tuple

from .vocabulario import PESOS, TOPE_TIPO_DISTINTO


def puntuar(foto: Mapping[str, Any], prenda: Mapping[str, Any]) -> Tuple[int, List[str]]:
    """Devuelve `(puntos 0-100, atributos que coinciden)`, en el orden de `PESOS`."""
    puntos = 0
    coincidencias: List[str] = []

    for atributo, peso in PESOS.items():
        a, b = foto.get(atributo), prenda.get(atributo)
        if a is None or b is None:
            continue
        if a == b:
            puntos += peso
            coincidencias.append(atributo)
        elif atributo == "color_dominante":
            if a in (prenda.get("colores_secundarios") or []) or b in (foto.get("colores_secundarios") or []):
                puntos += peso // 2
                coincidencias.append(atributo)

    tipo_foto, tipo_prenda = foto.get("tipo_prenda"), prenda.get("tipo_prenda")
    if tipo_foto is not None and tipo_prenda is not None and tipo_foto != tipo_prenda:
        puntos = min(puntos, TOPE_TIPO_DISTINTO)

    return puntos, coincidencias


def ordenar(resultados: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Mayor puntuación primero; a igual puntuación, `id_producto` ascendente (resultado estable)."""
    return sorted(resultados, key=lambda r: (-r["puntuacion"], r["id_producto"]))
