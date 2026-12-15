"""Vocabulario cerrado de atributos visuales y pesos de la puntuación (CU-I01, `plan.md`).

La IA solo puede responder con estos valores (`responseSchema`) y el servidor revalida su salida:
un valor fuera de lista se trata como nulo. Los pesos suman 100.
"""

from typing import Any, Dict, List, Optional, Tuple

COLORES: Tuple[str, ...] = (
    "negro", "blanco", "beige", "gris", "marron", "rojo", "rosa", "naranja", "amarillo", "verde",
    "azul", "celeste", "morado", "dorado", "plateado", "multicolor",
)

VOCABULARIO: Dict[str, Tuple[str, ...]] = {
    "tipo_prenda": (
        "vestido", "blusa", "camisa", "camiseta", "top", "falda", "pantalon", "jean", "short",
        "chaqueta", "abrigo", "saco", "sueter", "enterizo", "conjunto", "otro",
    ),
    "color_dominante": COLORES,
    "estampado": (
        "liso", "floral", "rayas", "cuadros", "lunares", "animal", "geometrico", "abstracto", "otro",
    ),
    "largo": ("corto", "medio", "midi", "largo", "no_aplica"),
    "silueta": ("ajustada", "recta", "holgada", "evase", "oversize"),
    "manga": ("sin_manga", "tirantes", "corta", "tres_cuartos", "larga", "globo"),
    "escote": (
        "redondo", "v", "cuadrado", "barco", "halter", "cuello_camisa", "alto", "no_aplica",
    ),
    "tejido": ("algodon", "denim", "seda_satin", "punto", "lino", "cuero", "encaje", "gasa", "otro"),
}

PESOS: Dict[str, int] = {
    "tipo_prenda": 30,
    "color_dominante": 25,
    "estampado": 15,
    "largo": 10,
    "silueta": 8,
    "manga": 5,
    "escote": 4,
    "tejido": 3,
}

ATRIBUTOS: Tuple[str, ...] = tuple(PESOS)
MAX_COLORES_SECUNDARIOS = 3
PUNTUACION_MINIMA = 40
TOPE_TIPO_DISTINTO = 39


def normalizar_valor(atributo: str, valor: Any) -> Optional[str]:
    """Devuelve el valor si pertenece al vocabulario del atributo; si no, `None`."""
    if not isinstance(valor, str):
        return None
    limpio = valor.strip().lower()
    return limpio if limpio in VOCABULARIO[atributo] else None


def normalizar_colores(valores: Any) -> List[str]:
    """Colores secundarios válidos, sin repetir y como máximo tres."""
    if not isinstance(valores, (list, tuple)):
        return []
    resultado: List[str] = []
    for valor in valores:
        color = normalizar_valor("color_dominante", valor)
        if color and color not in resultado:
            resultado.append(color)
    return resultado[:MAX_COLORES_SECUNDARIOS]


def normalizar_atributos(crudos: Dict[str, Any]) -> Dict[str, Any]:
    """Atributos revalidados contra el vocabulario (lo que no encaja queda en `None`)."""
    atributos: Dict[str, Any] = {a: normalizar_valor(a, crudos.get(a)) for a in ATRIBUTOS}
    atributos["colores_secundarios"] = normalizar_colores(crudos.get("colores_secundarios"))
    return atributos
