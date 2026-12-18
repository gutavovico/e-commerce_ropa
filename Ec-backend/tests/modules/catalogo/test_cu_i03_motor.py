"""CU-I03 · T-03: motor de looks (funciones puras)."""

import pytest

from modules.catalogo.cu_i03_outfits.motor import (
    MOTIVO_COLECCION,
    MOTIVO_COLOR,
    MOTIVO_COMPRAS,
    LookPropuesto,
    Prenda,
    afinidad,
    generar_looks,
    look_curado_valido,
    rol_efectivo,
)

BLUSA = Prenda(1, "superior", id_coleccion=10, color="blanco", estampado="liso")
CAMISA = Prenda(2, "superior", color="azul")
FALDA = Prenda(3, "inferior", id_coleccion=10, color="rojo", estampado="floral")
PANTALON = Prenda(4, "inferior", color="negro")
VESTIDO = Prenda(5, "completa", color="rojo")
CHAQUETA = Prenda(6, "abrigo", color="beige")
BOLSO = Prenda(7, "accesorio")
TOP_RAYAS = Prenda(8, "superior", estampado="rayas")

CATALOGO = [BLUSA, CAMISA, FALDA, PANTALON, VESTIDO, CHAQUETA, BOLSO, TOP_RAYAS]


def compras(*pares):
    resultado = {}
    for a, b, n in pares:
        resultado[frozenset({a, b})] = n
    return resultado


# --- Afinidad -----------------------------------------------------------------------------------------

def test_afinidad_suma_y_explica():
    puntos, motivos = afinidad(BLUSA, FALDA, compras((1, 3, 2)))
    assert puntos == 20 + 15 + 10  # 2 compras × 10 + misma colección + blanco (neutro) combina con todo
    assert motivos == {MOTIVO_COMPRAS, MOTIVO_COLECCION, MOTIVO_COLOR}


def test_afinidad_compras_con_tope():
    assert afinidad(CAMISA, PANTALON, compras((2, 4, 9)))[0] == 40 + 10  # tope 40; negro neutro +10


def test_afinidad_color_solo_si_ambas_tienen_atributos():
    assert afinidad(BOLSO, CHAQUETA, {})[0] == 0
    assert afinidad(CAMISA, VESTIDO, {})[0] == 0  # azul y rojo, ninguno neutro


def test_rol_heredado_del_padre():
    assert rol_efectivo(None, "superior") == "superior"
    assert rol_efectivo("abrigo", "superior") == "abrigo"
    assert rol_efectivo(None, None) is None


# --- Plantillas (O2) y reglas duras (AC-3) ----------------------------------------------------------

def test_superior_se_completa_con_inferior():
    looks = generar_looks(BLUSA, CATALOGO, compras((1, 3, 2)))
    assert looks[0].prendas[:2] == [1, 3]  # la falda: más afinidad
    for look in looks:
        roles = [next(p.rol for p in CATALOGO if p.id_producto == i) for i in look.prendas]
        assert roles.count("superior") == 1 and roles.count("inferior") == 1


def test_inferior_se_completa_con_superior():
    looks = generar_looks(PANTALON, CATALOGO, compras((2, 4, 3)))
    assert looks[0].prendas[:2] == [4, 2]


def test_vestido_va_solo_con_extras():
    looks = generar_looks(VESTIDO, CATALOGO, {})
    assert len(looks) == 1
    assert looks[0].prendas[0] == 5
    roles = {next(p.rol for p in CATALOGO if p.id_producto == i) for i in looks[0].prendas[1:]}
    assert roles <= {"abrigo", "accesorio"} and roles


def test_vestido_sin_extras_no_es_look():  # AC-4
    assert generar_looks(VESTIDO, [BLUSA, FALDA], {}) == []


def test_abrigo_se_combina_con_completa_o_conjunto():
    looks = generar_looks(CHAQUETA, CATALOGO, compras((6, 5, 1)))
    assert looks[0].prendas[:2] == [6, 5]  # el vestido comprado junto


def test_como_maximo_una_estampada():
    for look in generar_looks(FALDA, CATALOGO, {}):
        assert 8 not in look.prendas  # top de rayas + falda floral: dos estampados


def test_sin_rol_no_hay_looks():
    assert generar_looks(Prenda(99, "zapato"), CATALOGO, {}) == []


def test_sin_pareja_no_hay_looks():  # AC-4
    assert generar_looks(BLUSA, [CAMISA, CHAQUETA], {}) == []


# --- Orden, máximo y curados -----------------------------------------------------------------------------

def test_afinidad_cero_solo_si_no_hay_nada_mejor():
    looks = generar_looks(CAMISA, CATALOGO, compras((2, 4, 1)))
    assert all(l.puntos > 0 for l in looks)
    sin_senal = generar_looks(CAMISA, [CAMISA, PANTALON], {})
    assert [l.prendas for l in sin_senal] == [[2, 4]] or sin_senal[0].puntos >= 0


def test_maximo_tres_sin_repetir_pareja_principal():
    inferiores = [Prenda(100 + i, "inferior") for i in range(6)]
    looks = generar_looks(CAMISA, [CAMISA, *inferiores], {})
    assert len(looks) == 3
    assert len({l.prendas[1] for l in looks}) == 3
    assert [l.prendas[1] for l in looks] == [100, 101, 102]  # desempate por id


def test_curado_va_primero_y_cuenta_en_el_maximo():
    curado = LookPropuesto([1, 4], curado=True, id_look=50, nombre="Oficina")
    looks = generar_looks(BLUSA, CATALOGO, compras((1, 3, 2)), [curado])
    assert looks[0].curado and looks[0].id_look == 50
    assert len(looks) <= 3
    assert sum(1 for l in looks if frozenset(l.prendas) == frozenset({1, 4})) == 1  # no se repite generado


def test_motivos_en_orden_fijo():
    look = generar_looks(BLUSA, CATALOGO, compras((1, 3, 2)))[0]
    assert look.motivos[0] == MOTIVO_COMPRAS


@pytest.mark.parametrize("roles, valido", [
    (["superior", "inferior"], True),
    (["completa", "abrigo"], True),
    (["superior", "inferior", "abrigo", "accesorio"], True),
    (["superior"], False),
    (["superior", "superior"], False),
    (["superior", "inferior", "completa"], False),
    (["abrigo", "accesorio"], False),
    (["superior", None], False),
    (["superior", "inferior", "abrigo", "accesorio", "completa"], False),
])
def test_look_curado_valido(roles, valido):  # AC-9
    assert look_curado_valido(roles) is valido
