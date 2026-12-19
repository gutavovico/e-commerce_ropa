"""Pruebas del motor puro de CU-I05."""

from decimal import Decimal as D

from modules.catalogo.cu_i05_lista_deseos import motor
from modules.catalogo.cu_i05_lista_deseos.motor import Estado, decidir, hay_stock


def test_vuelve_el_stock_avisa_una_vez():
    d = decidir(Estado(False, D("100")), Estado(True, D("100")), True)
    assert d.avisar_stock and not d.avisar_precio
    # la siguiente pasada, con el estado ya actualizado, no repite
    assert not decidir(d.nuevo, Estado(True, D("100")), True).avisar_stock


def test_se_agota_y_vuelve_avisa_de_nuevo():
    sin = decidir(Estado(True, D("100")), Estado(False, D("100")), True)
    assert not sin.avisar_stock
    assert decidir(sin.nuevo, Estado(True, D("100")), True).avisar_stock


def test_bajada_avisa_subida_no_y_bajada_posterior_si():
    baja = decidir(Estado(True, D("100")), Estado(True, D("80")), True)
    assert baja.avisar_precio and baja.precio_anterior == D("100")
    sube = decidir(baja.nuevo, Estado(True, D("120")), True)
    assert not sube.avisar_precio and sube.nuevo.precio == D("120")
    assert decidir(sube.nuevo, Estado(True, D("90")), True).avisar_precio


def test_sin_alertas_no_avisa_pero_actualiza_el_estado():
    d = decidir(Estado(False, D("100")), Estado(True, D("50")), False)
    assert not d.avisar_stock and not d.avisar_precio
    assert d.nuevo == Estado(True, D("50"))


def test_mismo_estado_no_avisa():
    d = decidir(Estado(True, D("100")), Estado(True, D("100")), True)
    assert not d.avisar_stock and not d.avisar_precio


def test_hay_stock_por_talla_o_cualquiera():
    stock = {1: 0, 2: 3}
    assert hay_stock(stock, None)
    assert hay_stock(stock, 2)
    assert not hay_stock(stock, 1)
    assert not hay_stock(stock, 9)
    assert not hay_stock({}, None)


def test_r9_promociones_aplicables_por_alcance_y_categoria_padre():
    P = motor.Promocion
    promos = [P(1, "global", None, None), P(2, "categoria", 5, None), P(3, "categoria", 7, None),
              P(4, "producto", None, 9), P(5, "producto", None, 8)]
    aplic = motor.promociones_aplicables(promos, 9, 10, {10: 5, 5: None})
    assert [p.id_promocion for p in aplic] == [1, 2, 4]
    assert [p.id_promocion for p in motor.promociones_nuevas(aplic, [1])] == [2, 4]
    assert motor.categorias_de(10, {10: 10}) == {10}  # un ciclo no cuelga
