"""Motor puro de CU-I04: cobertura, reposición sugerida y transferencias entre sucursales.

Sin base de datos ni FastAPI: recibe filas de inventario con sus ventas de la ventana y devuelve
sugerencias. Todo cálculo usa `Decimal` y enteros; nada se inventa: sin ventas, la cobertura es
`None` («sin movimiento»).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class FilaStock:
    """Una fila de `inventario_sucursal` con las unidades vendidas en la ventana."""

    id_sucursal: int
    id_variante: int
    id_temporada: int
    disponible: int
    stock_minimo: int
    vendidas: int
    # Tope de lo que puede salir en una sola transferencia (la fila de origen y su propio mínimo);
    # `None` = sin tope adicional.
    cedible: int | None = None


@dataclass(frozen=True)
class Reposicion:
    fila: FilaStock
    ventas_diarias: Decimal
    cobertura_dias: Decimal | None
    sugerido: int


@dataclass(frozen=True)
class Transferencia:
    origen: FilaStock
    destino: FilaStock
    cantidad: int
    ventas_diarias_origen: Decimal
    cobertura_origen: Decimal | None
    cobertura_destino: Decimal | None


@dataclass
class Resultado:
    reposicion: list[Reposicion] = field(default_factory=list)
    transferencias: list[Transferencia] = field(default_factory=list)


_DOS_DECIMALES = Decimal("0.01")


def ventas_diarias(vendidas: int, ventana: int) -> Decimal:
    return (Decimal(vendidas) / Decimal(ventana)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def cobertura(disponible: int, diarias: Decimal) -> Decimal | None:
    if diarias <= 0:
        return None
    return (Decimal(disponible) / diarias).quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)


def _demanda_objetivo(diarias: Decimal, objetivo: int) -> int:
    return math.ceil(diarias * objetivo)


def en_riesgo(fila: FilaStock, cob: Decimal | None, objetivo: int) -> bool:
    return fila.disponible <= fila.stock_minimo or (cob is not None and cob < objetivo)


def cantidad_sugerida(fila: FilaStock, diarias: Decimal, objetivo: int) -> int:
    meta = max(fila.stock_minimo + 1, _demanda_objetivo(diarias, objetivo))
    return max(1, meta - fila.disponible)


def excedente(fila: FilaStock, diarias: Decimal, cob: Decimal | None, objetivo: int) -> int:
    """Unidades que la sucursal puede ceder sin quedar bajo su mínimo ni bajo el objetivo."""
    con_exceso = (cob is not None and cob > 2 * objetivo) or (
        cob is None and fila.disponible > fila.stock_minimo
    )
    if not con_exceso:
        return 0
    reserva = max(fila.stock_minimo, _demanda_objetivo(diarias, objetivo))
    sobra = max(0, fila.disponible - reserva)
    return sobra if fila.cedible is None else min(sobra, max(0, fila.cedible))


def _clave_urgencia(r: Reposicion) -> tuple:
    # Sin movimiento (y por tanto en riesgo por el mínimo) primero; luego cobertura ascendente.
    sin_mov = r.cobertura_dias is None
    return (
        0 if sin_mov else 1,
        r.cobertura_dias if r.cobertura_dias is not None else Decimal(0),
        r.fila.disponible - r.fila.stock_minimo,
        r.fila.id_sucursal,
        r.fila.id_variante,
        r.fila.id_temporada,
    )


def calcular(filas: list[FilaStock], ventana: int, objetivo: int) -> Resultado:
    """Calcula la reposición sugerida (R3) y las transferencias (R4) de un conjunto de filas."""
    resultado = Resultado()
    restante: dict[FilaStock, int] = {}
    metricas: dict[FilaStock, tuple[Decimal, Decimal | None]] = {}

    for fila in filas:
        diarias = ventas_diarias(fila.vendidas, ventana)
        cob = cobertura(fila.disponible, diarias)
        metricas[fila] = (diarias, cob)
        if en_riesgo(fila, cob, objetivo):
            resultado.reposicion.append(
                Reposicion(fila, diarias, cob, cantidad_sugerida(fila, diarias, objetivo))
            )
        else:
            sobra = excedente(fila, diarias, cob, objetivo)
            if sobra > 0:
                restante[fila] = sobra

    resultado.reposicion.sort(key=_clave_urgencia)

    for rep in resultado.reposicion:
        candidatos = [
            f for f, sobra in restante.items()
            if sobra > 0 and f.id_variante == rep.fila.id_variante and f.id_sucursal != rep.fila.id_sucursal
        ]
        if not candidatos:
            continue
        origen = min(candidatos, key=lambda f: (-restante[f], f.id_sucursal, f.id_temporada))
        cantidad = min(restante[origen], rep.sugerido)
        restante[origen] -= cantidad
        diarias_o, cob_o = metricas[origen]
        resultado.transferencias.append(
            Transferencia(origen, rep.fila, cantidad, diarias_o, cob_o, rep.cobertura_dias)
        )
    return resultado
