"""CU-I06 · T-01: motor puro del puntaje de salud."""

import pytest

from modules.plataforma.cu_i06_salud_empresas import motor
from modules.plataforma.cu_i06_salud_empresas.motor import Senales


def s(**kw):
    base = dict(ventas_30=10, ventas_30_previos=10, dias_sin_acceso=0, eventos_30=20, dias_para_vencer=60,
                suscripcion_vigente=True, es_nueva=False)
    base.update(kw)
    return Senales(**base)


def test_empresa_plena_puntua_100_sin_motivos():
    r = motor.puntuar(s())
    assert (r.puntaje, r.semaforo, r.motivos) == (100, "sana", [])
    assert r.componentes == {"comercial": 35, "personal": 25, "operativa": 15, "suscripcion": 25}


def test_todo_en_cero_es_riesgo_con_cada_motivo():
    r = motor.puntuar(s(ventas_30=0, dias_sin_acceso=None, eventos_30=0, dias_para_vencer=-3, suscripcion_vigente=False))
    assert (r.puntaje, r.semaforo) == (0, "riesgo")
    assert r.motivos == ["Sin ventas pagadas en los últimos 30 días", "Ningún empleado ha iniciado sesión",
                         "Sin actividad operativa en 30 días", "Suscripción vencida o inexistente"]


def test_ventas_en_caida_proporcional_y_sin_historial_previo_cuenta_completo():
    assert motor.puntuar(s(ventas_30=5, ventas_30_previos=10)).componentes["comercial"] == 18  # 17,5 → 18
    assert "Ventas en caída: 5 en 30 días frente a 10" in motor.puntuar(s(ventas_30=5, ventas_30_previos=10)).motivos[0]
    assert motor.puntuar(s(ventas_30=3, ventas_30_previos=0)).componentes["comercial"] == 35


def test_empresa_nueva_no_se_penaliza_por_ventas():
    r = motor.puntuar(s(ventas_30=0, ventas_30_previos=0, es_nueva=True))
    assert r.componentes["comercial"] == 35
    assert not any("ventas" in m.lower() for m in r.motivos)


@pytest.mark.parametrize("dias,esperado", [(0, 25), (15, 12), (30, 0), (90, 0)])
def test_personal_lineal_hasta_30_dias(dias, esperado):
    assert motor.puntuar(s(dias_sin_acceso=dias)).componentes["personal"] == esperado


@pytest.mark.parametrize("dias,esperado,motivo", [(60, 25, None), (15, 12, "vence en 15 días"), (0, 0, "vence en 0 días")])
def test_suscripcion_por_dias_para_vencer(dias, esperado, motivo):
    r = motor.puntuar(s(dias_para_vencer=dias))
    assert r.componentes["suscripcion"] == esperado
    assert (motivo is None and not r.motivos) or any(motivo in m for m in r.motivos)


@pytest.mark.parametrize("puntaje,color", [(100, "sana"), (70, "sana"), (69, "observacion"), (40, "observacion"),
                                           (39, "riesgo"), (0, "riesgo")])
def test_umbrales_del_semaforo(puntaje, color):
    assert motor.semaforo(puntaje) == color


@pytest.mark.parametrize("uso,limite,esperado", [(4, 5, True), (3, 5, False), (5, 5, True), (9, None, False), (1, 0, False)])
def test_oportunidad_de_plan_al_80_por_ciento(uso, limite, esperado):
    assert motor.oportunidad(uso, limite) is esperado
