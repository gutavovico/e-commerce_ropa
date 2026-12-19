"""Motor puro de CU-I06: puntaje de salud 0–100 de una empresa a partir de señales reales.

Sin base de datos. Pesos aprobados (spec R1): comercial 35, personal 25, operativa 15, suscripción 25.
Semáforo (R2): sana ≥ 70, observación 40–69, riesgo < 40.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PESOS = {"comercial": 35, "personal": 25, "operativa": 15, "suscripcion": 25}
UMBRAL_SANA = 70
UMBRAL_OBSERVACION = 40
DIAS_PERSONAL_MAX = 30       # sin accesos durante 30 días o más: la señal vale 0
EVENTOS_ACTIVIDAD_PLENA = 20  # 20 eventos de bitácora en 30 días = actividad completa
DIAS_SUSCRIPCION_PLENA = 30  # vence en 30 días o más: la señal vale 1
UMBRAL_OPORTUNIDAD = 0.8


@dataclass(frozen=True)
class Senales:
    ventas_30: int
    ventas_30_previos: int
    dias_sin_acceso: int | None  # None: ningún empleado entró nunca
    eventos_30: int
    dias_para_vencer: int | None  # None: sin suscripción; negativo: vencida
    suscripcion_vigente: bool
    es_nueva: bool


@dataclass(frozen=True)
class Salud:
    puntaje: int
    semaforo: str
    motivos: list[str] = field(default_factory=list)
    componentes: dict[str, int] = field(default_factory=dict)  # puntos obtenidos por señal


def _comercial(s: Senales) -> float:
    if s.es_nueva:
        return 1.0  # R6: una empresa nueva no se penaliza por no tener historial
    if s.ventas_30 == 0:
        return 0.0
    if s.ventas_30_previos == 0:
        return 1.0
    return min(1.0, s.ventas_30 / s.ventas_30_previos)


def _personal(s: Senales) -> float:
    if s.dias_sin_acceso is None:
        return 0.0
    return max(0.0, 1 - max(0, s.dias_sin_acceso) / DIAS_PERSONAL_MAX)


def _operativa(s: Senales) -> float:
    return min(1.0, max(0, s.eventos_30) / EVENTOS_ACTIVIDAD_PLENA)


def _suscripcion(s: Senales) -> float:
    if not s.suscripcion_vigente or s.dias_para_vencer is None or s.dias_para_vencer < 0:
        return 0.0
    return min(1.0, s.dias_para_vencer / DIAS_SUSCRIPCION_PLENA)


def semaforo(puntaje: int) -> str:
    if puntaje >= UMBRAL_SANA:
        return "sana"
    if puntaje >= UMBRAL_OBSERVACION:
        return "observacion"
    return "riesgo"


def _motivos(s: Senales, fr: dict[str, float]) -> list[str]:
    m: list[str] = []
    if not s.es_nueva:
        if s.ventas_30 == 0:
            m.append("Sin ventas pagadas en los últimos 30 días")
        elif fr["comercial"] < 1:
            m.append(f"Ventas en caída: {s.ventas_30} en 30 días frente a {s.ventas_30_previos} en los 30 anteriores")
    if s.dias_sin_acceso is None:
        m.append("Ningún empleado ha iniciado sesión")
    elif s.dias_sin_acceso >= 7:
        m.append(f"Ningún empleado entra desde hace {s.dias_sin_acceso} días")
    if s.eventos_30 == 0:
        m.append("Sin actividad operativa en 30 días")
    if not s.suscripcion_vigente or s.dias_para_vencer is None or s.dias_para_vencer < 0:
        m.append("Suscripción vencida o inexistente")
    elif s.dias_para_vencer <= 15:
        m.append(f"La suscripción vence en {s.dias_para_vencer} días")
    return m


def puntuar(s: Senales) -> Salud:
    fr = {"comercial": _comercial(s), "personal": _personal(s), "operativa": _operativa(s),
          "suscripcion": _suscripcion(s)}
    componentes = {k: round(fr[k] * PESOS[k]) for k in PESOS}
    puntaje = max(0, min(100, round(sum(fr[k] * PESOS[k] for k in PESOS))))
    return Salud(puntaje=puntaje, semaforo=semaforo(puntaje), motivos=_motivos(s, fr), componentes=componentes)


def oportunidad(uso: int, limite: int | None) -> bool:
    """Uso ≥ 80 % de un límite del plan (un límite nulo o 0 = sin límite: nunca es oportunidad)."""
    return bool(limite) and uso / limite >= UMBRAL_OPORTUNIDAD
