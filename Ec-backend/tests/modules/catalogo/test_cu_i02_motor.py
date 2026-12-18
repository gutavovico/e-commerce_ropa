"""CU-I02 · T-03: motor de recomendación de talla (funciones puras)."""

import pytest

from modules.catalogo.cu_i02_asesor_talla.motor import (
    CambioTalla,
    CompraConservada,
    FilaGuia,
    Talla,
    calce,
    candidatas,
    por_historial,
    por_medidas,
    por_preferida,
    recomendar,
)

XS, S, M, L, XL = (Talla(1, "XS", 1), Talla(2, "S", 2), Talla(3, "M", 3), Talla(4, "L", 4), Talla(5, "XL", 5))
T36, T38, T40 = Talla(7, "36", 10), Talla(8, "38", 11), Talla(9, "40", 12)
UNICA = Talla(12, "Única", 15)
LETRAS = [S, M, L]

GUIA = [
    FilaGuia(S, {"busto": (80, 87), "cintura": (60, 67), "cadera": (86, 93)}),
    FilaGuia(M, {"busto": (88, 95), "cintura": (68, 75), "cadera": (94, 101)}),
    FilaGuia(L, {"busto": (96, 103), "cintura": (76, 83), "cadera": (102, 109)}),
]


def compras(*tallas):
    return [CompraConservada(t, i) for i, t in enumerate(tallas)]


def cambios(*pares):
    return [CambioTalla(d, n) for d, n in pares]


def rec(**k):
    base = dict(tallas_prenda=LETRAS, medidas={}, guia=[], nombre_categoria="Blusas", compras=[],
                talla_preferida=None, cambios_prenda=[])
    base.update(k)
    return recomendar(**base)


# --- Sistemas y candidatas ---------------------------------------------------------------------------

def test_sistema_por_codigo():
    assert (M.sistema, T38.sistema, UNICA.sistema) == ("letras", "numerica", "unica")


def test_ac8_talla_unica_o_una_sola_talla_sin_eleccion():
    assert candidatas([UNICA]) == []
    assert candidatas([M]) == []
    assert candidatas([M, M]) == []
    assert rec(tallas_prenda=[UNICA], talla_preferida="Única") is None


def test_candidatas_ordenadas():
    assert candidatas([L, S, M]) == [S, M, L]


# --- Fuente 1: medidas + guía ------------------------------------------------------------------------

def test_medidas_tres_dentro_alta():
    assert por_medidas({"busto": 90, "cintura": 70, "cadera": 96}, GUIA, LETRAS) == (M, "alta", 3)


def test_medidas_una_dentro_media():
    assert por_medidas({"busto": 99}, GUIA, LETRAS) == (L, "media", 1)


def test_medidas_empate_gana_la_mayor():
    # busto encaja en M y cintura en L: empate 1 a 1 -> L
    assert por_medidas({"busto": 90, "cintura": 80}, GUIA, LETRAS)[0] == L


def test_medidas_fuera_de_todo_rango():
    assert por_medidas({"busto": 130}, GUIA, LETRAS) is None


def test_medidas_ignora_tallas_que_la_prenda_no_tiene():
    assert por_medidas({"busto": 90, "cintura": 70}, GUIA, [S, L]) is None


# --- Fuente 2: historial ------------------------------------------------------------------------------

def test_historial_mas_repetida_alta_con_tres():
    assert por_historial(compras(M, M, L, M), LETRAS) == (M, "alta", 3)


def test_historial_media_y_empate_por_la_mas_reciente():
    assert por_historial(compras(S, L), LETRAS) == (L, "media", 1)


def test_historial_otro_sistema_no_cuenta():  # AC-4
    assert por_historial(compras(T38, T38, T38), LETRAS) is None


# --- Fuente 3: preferida ------------------------------------------------------------------------------

def test_preferida_sin_mayusculas():
    assert por_preferida(" m ", LETRAS) == M
    assert por_preferida("38", LETRAS) is None


# --- Prioridad entre fuentes (AC-1, AC-3, AC-4) ------------------------------------------------------

def test_prioridad_medidas_sobre_historial_y_preferida():
    r = rec(medidas={"busto": 90, "cintura": 70}, guia=GUIA, compras=compras(L, L, L), talla_preferida="S")
    assert (r.talla, r.confianza) == (M, "alta")
    assert "medidas" in r.motivos[0]


def test_sin_guia_usa_el_historial():
    r = rec(medidas={"busto": 90}, compras=compras(L, L), talla_preferida="S")
    assert (r.talla, r.confianza) == (L, "media")
    assert "2 prendas de Blusas" in r.motivos[0]


def test_sin_historial_usa_la_preferida_con_confianza_baja():
    r = rec(talla_preferida="s")
    assert (r.talla, r.confianza, r.motivos) == (S, "baja", ["Según tu talla preferida (S)"])


def test_ac4_preferida_de_otro_sistema_pasa_a_ninguna():
    assert rec(tallas_prenda=[T36, T38, T40], talla_preferida="M") is None


def test_ac3_sin_ninguna_fuente():
    assert rec() is None


# --- Calce (A4, AC-2) --------------------------------------------------------------------------------

@pytest.mark.parametrize("pares, esperado", [
    ([(S, M), (M, L)], None),                              # 2 cambios: no llega al mínimo
    ([(S, M), (M, L), (L, M)], "pequeno"),                 # 2 de 3 a mayor
    ([(S, M), (M, L), (L, M), (M, S)], None),              # 2 de 4: no son dos tercios
    ([(S, M), (M, L), (S, L), (L, M)], "pequeno"),         # 3 de 4
    ([(L, M), (M, S), (XL, L)], "grande"),
    ([(M, T38), (L, T40), (S, T36)], None),                # cambios entre sistemas no cuentan
])
def test_calce_umbral(pares, esperado):
    assert calce(cambios(*pares))[0] == esperado


def test_ac2_prenda_que_talla_pequeno_sube_una_talla():
    r = rec(talla_preferida="M", cambios_prenda=cambios((S, M), (M, L), (S, M)))
    assert r.talla == L
    assert r.calce == "pequeno"
    assert "3 de 3 clientes la cambiaron por una talla mayor" in r.motivos[1]
    assert r.confianza == "baja"   # el ajuste no cambia la confianza de la fuente


def test_ac2_prenda_que_talla_grande_baja_una_talla():
    r = rec(talla_preferida="M", cambios_prenda=cambios((L, M), (M, S), (L, S)))
    assert r.talla == S


def test_ac2_en_el_extremo_se_mantiene_y_se_explica():
    r = rec(talla_preferida="L", cambios_prenda=cambios((S, M), (M, L), (S, L)))
    assert r.talla == L
    assert "no hay una talla mayor disponible" in r.motivos[1]
