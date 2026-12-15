"""CU-I01 · T-03: vocabulario cerrado y puntuación de parecido (funciones puras)."""

import pytest

from modules.catalogo.cu_i01_busqueda_visual.puntuacion import ordenar, puntuar
from modules.catalogo.cu_i01_busqueda_visual.vocabulario import (
    PESOS,
    PUNTUACION_MINIMA,
    normalizar_atributos,
)

VESTIDO_ROJO_FLORAL = {
    "tipo_prenda": "vestido",
    "color_dominante": "rojo",
    "colores_secundarios": ["blanco"],
    "estampado": "floral",
    "largo": "midi",
    "silueta": "evase",
    "manga": "globo",
    "escote": "v",
    "tejido": "gasa",
}


def test_pesos_suman_100():
    assert sum(PESOS.values()) == 100


def test_coincidencia_total_vale_100_y_lista_todos_los_atributos():  # AC-1
    puntos, coincidencias = puntuar(VESTIDO_ROJO_FLORAL, dict(VESTIDO_ROJO_FLORAL))
    assert puntos == 100
    assert coincidencias == list(PESOS)


def test_tipo_distinto_queda_por_debajo_del_minimo():  # AC-4: una falda roja no es un vestido rojo
    falda = dict(VESTIDO_ROJO_FLORAL, tipo_prenda="falda")
    puntos, coincidencias = puntuar(VESTIDO_ROJO_FLORAL, falda)
    assert puntos == 39
    assert puntos < PUNTUACION_MINIMA
    assert "tipo_prenda" not in coincidencias


@pytest.mark.parametrize(
    "foto, prenda",
    [
        ({"color_dominante": "rojo"}, {"color_dominante": "blanco", "colores_secundarios": ["rojo"]}),
        ({"color_dominante": "rojo", "colores_secundarios": ["blanco"]}, {"color_dominante": "blanco"}),
    ],
)
def test_color_dominante_en_secundarios_vale_la_mitad(foto, prenda):
    puntos, coincidencias = puntuar(foto, prenda)
    assert puntos == 12
    assert coincidencias == ["color_dominante"]


def test_nulos_no_suman_ni_restan():
    foto = {"tipo_prenda": "vestido", "color_dominante": None, "estampado": "floral"}
    prenda = {"tipo_prenda": "vestido", "color_dominante": "rojo", "estampado": None}
    assert puntuar(foto, prenda) == (30, ["tipo_prenda"])


def test_tipo_nulo_en_un_lado_no_aplica_el_tope():
    foto = dict(VESTIDO_ROJO_FLORAL, tipo_prenda=None)
    puntos, _ = puntuar(foto, VESTIDO_ROJO_FLORAL)
    assert puntos == 70


def test_ordenar_por_puntuacion_y_desempate_por_id():
    resultados = [
        {"id_producto": 9, "puntuacion": 55},
        {"id_producto": 3, "puntuacion": 80},
        {"id_producto": 2, "puntuacion": 55},
    ]
    assert [r["id_producto"] for r in ordenar(resultados)] == [3, 2, 9]


def test_normalizar_descarta_valores_fuera_de_vocabulario():
    crudos = {
        "tipo_prenda": " Vestido ",
        "color_dominante": "fucsia",          # no está en la lista
        "colores_secundarios": ["blanco", "blanco", "xx", "negro", "azul", "rojo"],
        "estampado": 7,                        # no es texto
        "largo": "midi",
    }
    atributos = normalizar_atributos(crudos)
    assert atributos["tipo_prenda"] == "vestido"
    assert atributos["color_dominante"] is None
    assert atributos["estampado"] is None
    assert atributos["largo"] == "midi"
    assert atributos["silueta"] is None
    assert atributos["colores_secundarios"] == ["blanco", "negro", "azul"]
