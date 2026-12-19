"""Pulido 1 · rótulos de prenda derivados solo de datos reales."""

from types import SimpleNamespace as N

import pytest

from modules.catalogo.presentacion_real import etiqueta_de, linea_de


def test_linea_coleccion_luego_categoria_y_nada_sin_datos():
    assert linea_de(N(coleccion=N(nombre="Otoño urbano"), categoria=N(nombre="Vestidos"))) == "OTOÑO URBANO"
    assert linea_de(N(coleccion=None, categoria=N(nombre="Vestidos"))) == "VESTIDOS"
    assert linea_de(N(coleccion=None, categoria=None)) is None


@pytest.mark.parametrize("pct,stock,esperado", [
    (20, 50, "−20 %"), (None, 0, "AGOTADA"), (None, 3, "ÚLTIMAS UNIDADES"), (None, 5, "ÚLTIMAS UNIDADES"),
    (None, 6, None), (None, None, None), (0, 0, "AGOTADA"),
])
def test_etiqueta_solo_con_dato(pct, stock, esperado):
    assert etiqueta_de(pct, stock) == esperado
