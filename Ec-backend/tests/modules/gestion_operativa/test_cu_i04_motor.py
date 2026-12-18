"""Pruebas del motor puro de CU-I04 (reposición y transferencias)."""

from decimal import Decimal

from modules.gestion_operativa.cu_i04_reposicion.motor import (
    FilaStock,
    calcular,
    cantidad_sugerida,
    cobertura,
    en_riesgo,
    excedente,
    ventas_diarias,
)


def fila(suc=1, var=10, temp=1, disp=10, minimo=2, vendidas=0):
    return FilaStock(suc, var, temp, disp, minimo, vendidas)


def test_ventas_diarias_y_cobertura():
    assert ventas_diarias(30, 30) == Decimal("1")
    assert cobertura(10, Decimal("1")) == Decimal("10.00")
    assert cobertura(10, Decimal("0")) is None  # sin movimiento, ni cero ni infinito


def test_riesgo_por_minimo_y_por_objetivo():
    assert en_riesgo(fila(disp=2, minimo=2), None, 14)  # en el mínimo, aun sin ventas
    assert not en_riesgo(fila(disp=3, minimo=2), None, 14)  # sin ventas y sobre el mínimo
    assert en_riesgo(fila(disp=10), Decimal("13.99"), 14)
    assert not en_riesgo(fila(disp=10), Decimal("14"), 14)


def test_cantidad_sugerida_cubre_objetivo_y_minimo():
    # 1 diaria x 14 = 14; hay 5 -> faltan 9
    assert cantidad_sugerida(fila(disp=5, minimo=2), Decimal("1"), 14) == 9
    # sin ventas: queda en mínimo+1
    assert cantidad_sugerida(fila(disp=2, minimo=2), Decimal("0"), 14) == 1
    assert cantidad_sugerida(fila(disp=0, minimo=4), Decimal("0"), 14) == 5


def test_excedente():
    # cobertura 40 > 28: reserva max(2, 14) -> sobran 26
    assert excedente(fila(disp=40), Decimal("1"), Decimal("40"), 14) == 26
    # cobertura 20 no supera 2x objetivo
    assert excedente(fila(disp=20), Decimal("1"), Decimal("20"), 14) == 0
    # sin movimiento sobre el mínimo: cede lo que pasa del mínimo
    assert excedente(fila(disp=9, minimo=3), Decimal("0"), None, 14) == 6
    assert excedente(fila(disp=3, minimo=3), Decimal("0"), None, 14) == 0


def test_calcular_empareja_deficit_con_el_mayor_exceso_y_no_reparte_dos_veces():
    filas = [
        fila(suc=1, disp=1, minimo=2, vendidas=30),  # déficit: 1 diaria, sugerido 13
        fila(suc=2, disp=1, minimo=2, vendidas=15),  # déficit menor urgencia
        fila(suc=3, disp=12, minimo=2, vendidas=0),  # sobran 10
        fila(suc=4, disp=8, minimo=2, vendidas=0),   # sobran 6
    ]
    r = calcular(filas, 30, 14)
    assert [x.fila.id_sucursal for x in r.reposicion] == [1, 2]
    t = r.transferencias
    assert (t[0].origen.id_sucursal, t[0].destino.id_sucursal, t[0].cantidad) == (3, 1, 10)
    # el excedente de la 3 ya se agotó: la segunda va desde la 4
    assert (t[1].origen.id_sucursal, t[1].destino.id_sucursal) == (4, 2)
    assert t[1].cantidad == 6
    # el origen nunca queda bajo su mínimo
    for x in t:
        assert x.origen.disponible - x.cantidad >= x.origen.stock_minimo


def test_desempate_por_id_y_solo_misma_variante():
    filas = [
        fila(suc=1, var=10, disp=0, minimo=1),
        fila(suc=3, var=10, disp=6, minimo=1),
        fila(suc=2, var=10, disp=6, minimo=1),
        fila(suc=4, var=99, disp=50, minimo=1),
    ]
    r = calcular(filas, 30, 14)
    assert len(r.transferencias) == 1
    assert r.transferencias[0].origen.id_sucursal == 2
    assert r.transferencias[0].cantidad == 2  # sugerido = mínimo+1 − 0


def test_sin_riesgo_no_hay_sugerencias():
    r = calcular([fila(disp=50, minimo=2, vendidas=30)], 30, 14)
    assert r.reposicion == [] and r.transferencias == []


def test_orden_por_urgencia():
    filas = [
        fila(suc=1, var=1, disp=10, minimo=2, vendidas=30),  # cobertura 10
        fila(suc=1, var=2, disp=4, minimo=2, vendidas=30),   # cobertura 4
        fila(suc=1, var=3, disp=1, minimo=2, vendidas=0),    # sin movimiento bajo mínimo
    ]
    assert [x.fila.id_variante for x in calcular(filas, 30, 14).reposicion] == [3, 2, 1]


def test_cedible_limita_el_excedente_a_la_fila_de_origen():
    origen = FilaStock(3, 10, 1, 12, 2, 0, cedible=4)
    r = calcular([fila(suc=1, disp=0, minimo=9), origen], 30, 14)
    assert r.transferencias[0].cantidad == 4
