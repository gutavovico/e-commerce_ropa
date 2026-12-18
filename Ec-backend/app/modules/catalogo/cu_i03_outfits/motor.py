"""Motor de looks de CU-I03. Funciones puras y deterministas (sin base de datos).

Un look incluye siempre la prenda vista y sigue la estructura O2: `superior + inferior` o `completa`, más
opcionalmente `abrigo` y `accesorio`. La afinidad entre dos prendas es explicable: compras conjuntas reales,
misma colección y armonía de color (con los atributos visuales de CU-I01, si existen).
"""

from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

ROLES = ("superior", "inferior", "completa", "abrigo", "accesorio")
NEUTROS = frozenset({"negro", "blanco", "beige", "gris"})
MAX_LOOKS = 3
MAX_POR_COMPRAS = 40
PUNTOS_POR_COMPRA = 10
PUNTOS_COLECCION = 15
PUNTOS_COLOR = 10
CANDIDATAS_POR_ROL = 5

MOTIVO_COMPRAS = "Otros clientes las compraron juntas"
MOTIVO_COLECCION = "De la misma colección"
MOTIVO_COLOR = "Colores que combinan"
ORDEN_MOTIVOS = (MOTIVO_COMPRAS, MOTIVO_COLECCION, MOTIVO_COLOR)

ComprasConjuntas = Mapping[FrozenSet[int], int]  # {frozenset({a, b}): ventas en que coinciden}


@dataclass(frozen=True)
class Prenda:
    id_producto: int
    rol: str
    id_coleccion: Optional[int] = None
    color: Optional[str] = None
    estampado: Optional[str] = None

    @property
    def estampada(self) -> bool:
        """Solo cuenta si se sabe (atributos visuales) y no es lisa."""
        return self.estampado is not None and self.estampado != "liso"


@dataclass
class LookPropuesto:
    prendas: List[int]
    puntos: int = 0
    motivos: List[str] = field(default_factory=list)
    curado: bool = False
    id_look: Optional[int] = None
    nombre: Optional[str] = None


def rol_efectivo(rol: Optional[str], rol_padre: Optional[str]) -> Optional[str]:
    """O1: el rol propio, o el del padre si la categoría no tiene."""
    return rol or rol_padre


def afinidad(a: Prenda, b: Prenda, compras: ComprasConjuntas) -> Tuple[int, Set[str]]:
    puntos, motivos = 0, set()
    juntas = compras.get(frozenset({a.id_producto, b.id_producto}), 0)
    if juntas > 0:
        puntos += min(juntas * PUNTOS_POR_COMPRA, MAX_POR_COMPRAS)
        motivos.add(MOTIVO_COMPRAS)
    if a.id_coleccion is not None and a.id_coleccion == b.id_coleccion:
        puntos += PUNTOS_COLECCION
        motivos.add(MOTIVO_COLECCION)
    if a.color and b.color and (a.color == b.color or a.color in NEUTROS or b.color in NEUTROS):
        puntos += PUNTOS_COLOR
        motivos.add(MOTIVO_COLOR)
    return puntos, motivos


def _valoracion(prendas: Sequence[Prenda], compras: ComprasConjuntas) -> Tuple[int, List[str]]:
    """Afinidad **media por par** (entera) y motivos. La media, y no la suma, permite comparar un look de 2 prendas
    con uno de 3: la suma premiaba tener más pares aunque encajaran peor."""
    total, motivos, pares = 0, set(), 0
    for a, b in combinations(prendas, 2):
        p, m = afinidad(a, b, compras)
        total += p
        motivos |= m
        pares += 1
    return (total // pares if pares else 0), [m for m in ORDEN_MOTIVOS if m in motivos]


def _valido(prendas: Sequence[Prenda]) -> bool:
    """AC-3: un rol por look y como máximo una prenda estampada (cuando se sabe)."""
    roles = [p.rol for p in prendas]
    return len(roles) == len(set(roles)) and sum(p.estampada for p in prendas) <= 1


def _mejores(vista: Prenda, pool: Iterable[Prenda], compras: ComprasConjuntas, n: int) -> List[Prenda]:
    """Las `n` de más afinidad con la vista (desempate por id)."""
    return sorted(pool, key=lambda p: (-afinidad(vista, p, compras)[0], p.id_producto))[:n]


def _bases(vista: Prenda, por_rol: Dict[str, List[Prenda]], compras: ComprasConjuntas) -> List[List[Prenda]]:
    """Combinaciones principales (O2) que contienen la vista."""
    mejores = {r: _mejores(vista, por_rol.get(r, []), compras, CANDIDATAS_POR_ROL) for r in ROLES}
    if vista.rol == "superior":
        return [[vista, c] for c in mejores["inferior"]]
    if vista.rol == "inferior":
        return [[vista, c] for c in mejores["superior"]]
    if vista.rol == "completa":
        return [[vista]]
    # abrigo / accesorio: una pieza completa o un conjunto superior + inferior
    bases = [[vista, c] for c in mejores["completa"]]
    bases += [[vista, s, i] for s in mejores["superior"] for i in mejores["inferior"]]
    return bases


def _afinidad_con_look(c: Prenda, look: Sequence[Prenda], compras: ComprasConjuntas) -> int:
    return sum(afinidad(c, p, compras)[0] for p in look)


def _con_extras(base: List[Prenda], por_rol: Dict[str, List[Prenda]], compras: ComprasConjuntas) -> List[Prenda]:
    """Añade el mejor abrigo y el mejor accesorio que sumen afinidad. Una base de una sola prenda (vestido) necesita
    al menos un extra, aunque no sume (no hay señal en contra)."""
    look = list(base)
    for rol in ("abrigo", "accesorio"):
        if any(p.rol == rol for p in look):
            continue
        opciones = [c for c in por_rol.get(rol, []) if _valido(look + [c])]
        if not opciones:
            continue
        mejor = max(opciones, key=lambda c: (_afinidad_con_look(c, look, compras), -c.id_producto))
        if _afinidad_con_look(mejor, look, compras) > 0 or len(look) == 1:
            look.append(mejor)
    return look


def generar_looks(
    vista: Prenda,
    candidatas: Sequence[Prenda],
    compras: ComprasConjuntas,
    curados: Sequence[LookPropuesto] = (),
) -> List[LookPropuesto]:
    """Hasta 3 looks con la vista: curados primero (AC-2), luego los generados por afinidad (AC-1, AC-3, AC-4)."""
    if vista.rol not in ROLES:
        return []
    por_rol: Dict[str, List[Prenda]] = {}
    for c in candidatas:
        if c.id_producto != vista.id_producto and c.rol in ROLES:
            por_rol.setdefault(c.rol, []).append(c)

    resultado: List[LookPropuesto] = list(curados)[:MAX_LOOKS]
    vistos = {frozenset(l.prendas) for l in resultado}

    generados: List[LookPropuesto] = []
    for base in _bases(vista, por_rol, compras):
        if not _valido(base):
            continue
        look = _con_extras(base, por_rol, compras)
        if len(look) < 2:  # un vestido sin nada que añadir no es un look
            continue
        puntos, motivos = _valoracion(look, compras)
        generados.append(LookPropuesto([p.id_producto for p in look], puntos, motivos))

    # «Afinidad 0 solo si no hay nada mejor»
    if any(g.puntos > 0 for g in generados):
        generados = [g for g in generados if g.puntos > 0]
    generados.sort(key=lambda g: (-g.puntos, sorted(g.prendas)))

    principales_usadas: Set[int] = set()
    for g in generados:
        if len(resultado) >= MAX_LOOKS:
            break
        clave = frozenset(g.prendas)
        principal = g.prendas[1] if len(g.prendas) > 1 else None
        if clave in vistos or (principal is not None and principal in principales_usadas):
            continue
        resultado.append(g)
        vistos.add(clave)
        if principal is not None:
            principales_usadas.add(principal)
    return resultado


def look_curado_valido(roles: Sequence[Optional[str]]) -> bool:
    """O2 para un look curado: 2–4 prendas con rol, un rol por prenda, y superior+inferior o una completa."""
    if not 2 <= len(roles) <= 4 or any(r not in ROLES for r in roles) or len(set(roles)) != len(roles):
        return False
    tiene_conjunto = "superior" in roles and "inferior" in roles
    tiene_completa = "completa" in roles
    return tiene_conjunto != tiene_completa  # uno de los dos, no ambos
