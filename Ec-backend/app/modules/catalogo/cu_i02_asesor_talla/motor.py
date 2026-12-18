"""Motor de recomendación de talla de CU-I02. Funciones puras y deterministas (sin base de datos).

Orden de fuentes (A1): medidas + guía → historial sin cambios → talla preferida. Cada fuente solo vale si su
talla está entre las tallas activas de la prenda y en su mismo sistema (A6, AC-4). Después se ajusta por el
calce de la prenda (A4). La confianza es un nivel, nunca un porcentaje (A2).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Sequence, Tuple

Sistema = Literal["letras", "numerica", "unica"]
Confianza = Literal["alta", "media", "baja"]
Calce = Literal["pequeno", "grande"]

MEDIDAS = ("busto", "cintura", "cadera")
MIN_CAMBIOS_CALCE = 3


@dataclass(frozen=True)
class Talla:
    id_talla: int
    codigo: str
    orden: int

    @property
    def sistema(self) -> Sistema:
        codigo = self.codigo.strip()
        if codigo.isdigit():
            return "numerica"
        if codigo.lower() in ("única", "unica"):
            return "unica"
        return "letras"


@dataclass(frozen=True)
class FilaGuia:
    talla: Talla
    rangos: Dict[str, Tuple[int, int]]  # medida -> (mínimo, máximo); solo las definidas


@dataclass(frozen=True)
class CompraConservada:
    talla: Talla
    orden_reciente: int  # mayor = más reciente


@dataclass(frozen=True)
class CambioTalla:
    devuelta: Talla
    nueva: Talla


@dataclass
class Recomendacion:
    talla: Talla
    confianza: Confianza
    motivos: List[str] = field(default_factory=list)
    calce: Optional[Calce] = None


def candidatas(tallas_prenda: Sequence[Talla]) -> List[Talla]:
    """Tallas recomendables de la prenda: sin repetir y ordenadas. Vacío si no hay elección (AC-8)."""
    unicas = {t.id_talla: t for t in tallas_prenda if t.sistema != "unica"}
    lista = sorted(unicas.values(), key=lambda t: t.orden)
    return lista if len(lista) >= 2 else []


def _valida(talla: Optional[Talla], cands: Sequence[Talla]) -> bool:
    return talla is not None and any(c.id_talla == talla.id_talla for c in cands)


def por_medidas(medidas: Dict[str, Optional[int]], guia: Sequence[FilaGuia],
                cands: Sequence[Talla]) -> Optional[Tuple[Talla, Confianza, int]]:
    """Fuente 1: la talla de la guía con más medidas del cliente dentro de rango (al menos una).
    Empate → la mayor. Devuelve (talla, confianza, medidas dentro)."""
    mejor: Optional[Tuple[Talla, int]] = None
    for fila in guia:
        if not _valida(fila.talla, cands):
            continue
        dentro = sum(
            1 for m, (minimo, maximo) in fila.rangos.items()
            if medidas.get(m) is not None and minimo <= medidas[m] <= maximo
        )
        if dentro == 0:
            continue
        if mejor is None or dentro > mejor[1] or (dentro == mejor[1] and fila.talla.orden > mejor[0].orden):
            mejor = (fila.talla, dentro)
    if mejor is None:
        return None
    return mejor[0], ("alta" if mejor[1] >= 2 else "media"), mejor[1]


def por_historial(compras: Sequence[CompraConservada],
                  cands: Sequence[Talla]) -> Optional[Tuple[Talla, Confianza, int]]:
    """Fuente 2: la talla más repetida entre las compras conservadas válidas. Empate → la más reciente.
    Devuelve (talla, confianza, compras de esa talla)."""
    cuentas: Dict[int, List[CompraConservada]] = {}
    for compra in compras:
        if _valida(compra.talla, cands):
            cuentas.setdefault(compra.talla.id_talla, []).append(compra)
    if not cuentas:
        return None
    grupo = max(cuentas.values(), key=lambda g: (len(g), max(c.orden_reciente for c in g)))
    return grupo[0].talla, ("alta" if len(grupo) >= 3 else "media"), len(grupo)


def por_preferida(talla_preferida: Optional[str], cands: Sequence[Talla]) -> Optional[Talla]:
    """Fuente 3: la talla preferida del cliente, si la prenda la tiene."""
    if not talla_preferida:
        return None
    buscada = talla_preferida.strip().lower()
    return next((c for c in cands if c.codigo.strip().lower() == buscada), None)


def calce(cambios: Sequence[CambioTalla]) -> Tuple[Optional[Calce], int, int]:
    """A4: (calce, cambios a mayor, cambios a menor). Solo cuentan cambios dentro del mismo sistema."""
    a_mayor = sum(1 for c in cambios if c.devuelta.sistema == c.nueva.sistema and c.nueva.orden > c.devuelta.orden)
    a_menor = sum(1 for c in cambios if c.devuelta.sistema == c.nueva.sistema and c.nueva.orden < c.devuelta.orden)
    total = a_mayor + a_menor
    if total < MIN_CAMBIOS_CALCE:
        return None, a_mayor, a_menor
    if a_mayor * 3 >= total * 2:
        return "pequeno", a_mayor, a_menor
    if a_menor * 3 >= total * 2:
        return "grande", a_mayor, a_menor
    return None, a_mayor, a_menor


def _vecina(talla: Talla, cands: Sequence[Talla], paso: int) -> Optional[Talla]:
    mismas = [c for c in cands if c.sistema == talla.sistema]
    indice = next((i for i, c in enumerate(mismas) if c.id_talla == talla.id_talla), None)
    if indice is None or not 0 <= indice + paso < len(mismas):
        return None
    return mismas[indice + paso]


def recomendar(
    tallas_prenda: Sequence[Talla],
    medidas: Dict[str, Optional[int]],
    guia: Sequence[FilaGuia],
    nombre_categoria: str,
    compras: Sequence[CompraConservada],
    talla_preferida: Optional[str],
    cambios_prenda: Sequence[CambioTalla],
) -> Optional[Recomendacion]:
    """Recomendación completa, o `None` si no hay elección o ninguna fuente sirve (AC-3, AC-4, AC-8)."""
    cands = candidatas(tallas_prenda)
    if not cands:
        return None

    rec: Optional[Recomendacion] = None
    resultado_medidas = por_medidas(medidas, guia, cands)
    if resultado_medidas:
        talla, confianza, dentro = resultado_medidas
        rec = Recomendacion(talla, confianza, [
            f"Según tus medidas y la guía de tallas de {nombre_categoria}"
            + (f" ({dentro} de tus medidas encajan)" if dentro > 1 else " (1 de tus medidas encaja)")
        ])
    if rec is None:
        resultado_historial = por_historial(compras, cands)
        if resultado_historial:
            talla, confianza, n = resultado_historial
            prendas = "prenda" if n == 1 else "prendas"
            rec = Recomendacion(talla, confianza, [
                f"Según {n} {prendas} de {nombre_categoria} que compraste en talla {talla.codigo} y no cambiaste"
            ])
    if rec is None:
        preferida = por_preferida(talla_preferida, cands)
        if preferida:
            rec = Recomendacion(preferida, "baja", [f"Según tu talla preferida ({preferida.codigo})"])
    if rec is None:
        return None

    tipo_calce, a_mayor, a_menor = calce(cambios_prenda)
    rec.calce = tipo_calce
    if tipo_calce is not None:
        total = a_mayor + a_menor
        hacia, paso = ("mayor", 1) if tipo_calce == "pequeno" else ("menor", -1)
        n_hacia = a_mayor if tipo_calce == "pequeno" else a_menor
        texto = "pequeño" if tipo_calce == "pequeno" else "grande"
        vecina = _vecina(rec.talla, cands, paso)
        detalle = f"{n_hacia} de {total} clientes la cambiaron por una talla {hacia}"
        if vecina is not None:
            rec.talla = vecina
            rec.motivos.append(f"Esta prenda talla {texto}: {detalle}; te sugerimos la {vecina.codigo}")
        else:
            rec.motivos.append(f"Esta prenda talla {texto} ({detalle}), pero no hay una talla {hacia} disponible")
    return rec
