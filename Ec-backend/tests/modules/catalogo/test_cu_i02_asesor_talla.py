"""CU-I02 · T-04, T-06 y T-07: servicio y router del asesor de talla (repositorio simulado).

El aislamiento entre empresas con RLS real se prueba en `tests/integracion/test_multitenant.py`.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import modules.catalogo.cu_i02_asesor_talla.servicio as servicio
from core.database import get_db
from core.deps import get_current_user, get_optional_current_user
from core.errors import NotFoundError, UnprocessableEntityError
from main import app
from modules.catalogo.cu_i02_asesor_talla.esquemas import FilaGuiaIn, GuiaTallasIn
from modules.catalogo.cu_i02_asesor_talla.motor import CambioTalla, CompraConservada, Talla
from modules.catalogo.cu_i02_asesor_talla.repositorio import AsesorTallaRepositorio as Repo
from modules.catalogo.cu_i02_asesor_talla.servicio import AsesorTallaServicio

S, M, L = Talla(2, "S", 2), Talla(3, "M", 3), Talla(4, "L", 4)
UNICA = Talla(12, "Única", 15)
BLUSAS = SimpleNamespace(id_categoria=5, nombre="Blusas", id_categoria_padre=None)


def fila_guia(talla, busto, cintura):
    orm = SimpleNamespace(busto_min=busto[0], busto_max=busto[1], cintura_min=cintura[0], cintura_max=cintura[1],
                          cadera_min=None, cadera_max=None)
    return orm, talla


GUIA = [fila_guia(S, (80, 87), (60, 67)), fila_guia(M, (88, 95), (68, 75)), fila_guia(L, (96, 103), (76, 83))]


@pytest.fixture
def repo(monkeypatch):
    estado = SimpleNamespace(
        producto=(SimpleNamespace(id_producto=13, nombre="Blusa"), BLUSAS),
        tallas=[S, M, L], guia={5: GUIA}, medidas={}, preferida=None, compras=[], cambios=[], bitacora=[],
        guardadas=None, categorias={5: BLUSAS},
    )
    monkeypatch.setattr(Repo, "producto", staticmethod(lambda db, i: estado.producto))
    monkeypatch.setattr(Repo, "tallas_activas", staticmethod(lambda db, i: estado.tallas))
    monkeypatch.setattr(Repo, "filas_guia", staticmethod(lambda db, c: estado.guia.get(c, [])))
    monkeypatch.setattr(Repo, "categoria", staticmethod(lambda db, c: estado.categorias.get(c)))
    monkeypatch.setattr(Repo, "datos_cliente", staticmethod(lambda db, c: (estado.medidas, estado.preferida)))
    monkeypatch.setattr(Repo, "compras_conservadas", staticmethod(lambda db, c, cat: estado.compras))
    monkeypatch.setattr(Repo, "cambios_de_talla", staticmethod(
        lambda db, i=None: [(13, "Blusa", c) for c in estado.cambios]))
    monkeypatch.setattr(Repo, "tallas_por_id", staticmethod(
        lambda db, ids: {t.id_talla: t for t in (S, M, L) if t.id_talla in ids}))
    monkeypatch.setattr(Repo, "reemplazar_guia", staticmethod(
        lambda db, c, filas: setattr(estado, "guardadas", (c, filas))))
    monkeypatch.setattr(Repo, "borrar_guia", staticmethod(lambda db, c: 1 if c in estado.guia else 0))
    monkeypatch.setattr(Repo, "categorias_con_guia", staticmethod(lambda db: [BLUSAS]))
    monkeypatch.setattr(servicio.ServicioBitacoraAuditoria, "registrar_evento_seguro",
                        classmethod(lambda cls, **k: estado.bitacora.append(k)))
    return estado


# --- Recomendación (T-04) ----------------------------------------------------------------------------

def test_ac1_por_medidas_con_confianza_y_motivo(repo):
    repo.medidas = {"busto": 90, "cintura": 70, "cadera": None}
    salida = AsesorTallaServicio.recomendar(MagicMock(), 13, id_cliente=7)
    r = salida.recomendacion
    assert (r.codigo, r.confianza) == ("M", "alta")
    assert r.motivos == ["Según tus medidas y la guía de tallas de Blusas (2 de tus medidas encajan)"]
    assert salida.guia.categoria == "Blusas"
    assert salida.guia.filas[1].busto == [88, 95]


def test_ac1_por_historial(repo):
    repo.compras = [CompraConservada(L, 0), CompraConservada(L, 1), CompraConservada(L, 2)]
    r = AsesorTallaServicio.recomendar(MagicMock(), 13, 7).recomendacion
    assert (r.codigo, r.confianza) == ("L", "alta")


def test_ac2_ajuste_por_calce(repo):
    repo.preferida = "S"
    repo.cambios = [CambioTalla(S, M), CambioTalla(S, M), CambioTalla(M, L)]
    salida = AsesorTallaServicio.recomendar(MagicMock(), 13, 7)
    assert salida.recomendacion.codigo == "M"
    assert salida.calce == "pequeno"


def test_ac3_sin_datos(repo):
    salida = AsesorTallaServicio.recomendar(MagicMock(), 13, 7)
    assert salida.recomendacion is None and salida.sin_recomendacion == "SIN_DATOS"


def test_ac7_visitante_ve_la_guia_sin_recomendacion(repo):
    salida = AsesorTallaServicio.recomendar(MagicMock(), 13, None)
    assert salida.sin_recomendacion == "SIN_SESION"
    assert salida.guia is not None and salida.recomendacion is None


def test_ac8_talla_unica(repo):
    repo.tallas = [UNICA]
    assert AsesorTallaServicio.recomendar(MagicMock(), 13, 7).sin_recomendacion == "TALLA_UNICA"


def test_guia_de_la_categoria_padre(repo):
    repo.producto = (SimpleNamespace(id_producto=13), SimpleNamespace(id_categoria=9, nombre="Blusas de seda",
                                                                     id_categoria_padre=5))
    repo.medidas = {"busto": 90}
    salida = AsesorTallaServicio.recomendar(MagicMock(), 13, 7)
    assert salida.guia.id_categoria == 5
    assert salida.recomendacion.codigo == "M"


def test_prenda_inexistente(repo):
    repo.producto = None
    with pytest.raises(NotFoundError):
        AsesorTallaServicio.recomendar(MagicMock(), 99, 7)


# --- Guías y calce (T-06) ----------------------------------------------------------------------------

def _guia(*filas):
    return GuiaTallasIn(filas=[FilaGuiaIn(**f) for f in filas])


def test_ac9_guarda_guia(repo):
    salida = AsesorTallaServicio.guardar_guia(MagicMock(), 5, _guia(
        {"id_talla": 2, "busto_min": 80, "busto_max": 87}, {"id_talla": 3, "busto_min": 88, "busto_max": 95}), 1)
    assert repo.guardadas[0] == 5 and len(repo.guardadas[1]) == 2
    assert repo.bitacora[0]["accion"] == "GUIA_TALLAS_GUARDADA"
    assert salida.categoria == "Blusas"


def test_ac9_rangos_solapados(repo):
    with pytest.raises(UnprocessableEntityError) as e:
        AsesorTallaServicio.guardar_guia(MagicMock(), 5, _guia(
            {"id_talla": 2, "busto_min": 80, "busto_max": 88}, {"id_talla": 3, "busto_min": 88, "busto_max": 95}))
    assert e.value.code == "GUIA_RANGOS_SOLAPADOS"
    assert repo.guardadas is None


def test_ac9_talla_repetida_o_inexistente(repo):
    with pytest.raises(UnprocessableEntityError):
        AsesorTallaServicio.guardar_guia(MagicMock(), 5, _guia(
            {"id_talla": 2, "busto_min": 80, "busto_max": 87}, {"id_talla": 2, "busto_min": 90, "busto_max": 95}))
    with pytest.raises(UnprocessableEntityError):
        AsesorTallaServicio.guardar_guia(MagicMock(), 5, _guia({"id_talla": 99, "busto_min": 80, "busto_max": 87}))


def test_ac9_categoria_inexistente(repo):
    with pytest.raises(NotFoundError):
        AsesorTallaServicio.guardar_guia(MagicMock(), 77, _guia({"id_talla": 2, "busto_min": 80, "busto_max": 87}))


@pytest.mark.parametrize("fila", [
    {"id_talla": 2},                                        # sin ninguna medida
    {"id_talla": 2, "busto_min": 80},                       # par incompleto
    {"id_talla": 2, "busto_min": 90, "busto_max": 80},      # mínimo > máximo
    {"id_talla": 2, "busto_min": 40, "busto_max": 80},      # fuera de 50–200
])
def test_ac9_filas_invalidas(fila):
    with pytest.raises(ValidationError):
        FilaGuiaIn(**fila)


def test_borrar_guia(repo):
    AsesorTallaServicio.borrar_guia(MagicMock(), 5, 1)
    with pytest.raises(NotFoundError):
        AsesorTallaServicio.borrar_guia(MagicMock(), 77, 1)


def test_ac10_informe_de_calce(repo):
    repo.cambios = [CambioTalla(S, M), CambioTalla(S, M), CambioTalla(M, L)]
    (fila,) = AsesorTallaServicio.informe_calce(MagicMock())
    assert (fila.id_producto, fila.cambios, fila.a_mayor, fila.a_menor, fila.calce) == (13, 3, 3, 0, "pequeno")


# --- HTTP (T-07) -------------------------------------------------------------------------------------

@pytest.fixture
def http(repo):
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_optional_current_user] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_http_visitante(http):
    r = http.get("/api/v1/asesor-talla/productos/13")
    assert r.status_code == 200
    assert r.json()["sin_recomendacion"] == "SIN_SESION"


def test_http_cliente_recibe_recomendacion(http, repo):
    repo.preferida = "M"
    app.dependency_overrides[get_optional_current_user] = lambda: SimpleNamespace(id_usuario=7, rol="cliente")
    r = http.get("/api/v1/asesor-talla/productos/13").json()
    assert r["recomendacion"] == {"id_talla": 3, "codigo": "M", "confianza": "baja",
                                  "motivos": ["Según tu talla preferida (M)"]}


def test_http_empleado_se_trata_como_visitante(http, repo):
    repo.preferida = "M"
    app.dependency_overrides[get_optional_current_user] = lambda: SimpleNamespace(id_usuario=1, rol="administrador")
    assert http.get("/api/v1/asesor-talla/productos/13").json()["sin_recomendacion"] == "SIN_SESION"


@pytest.mark.parametrize("rol", ["cliente", "cajero", "encargado_sucursal"])
@pytest.mark.parametrize("metodo, ruta", [("get", "/api/v1/asesor-talla/guias"),
                                          ("put", "/api/v1/asesor-talla/guias/5"),
                                          ("delete", "/api/v1/asesor-talla/guias/5"),
                                          ("get", "/api/v1/asesor-talla/calce")])
def test_http_ac11_solo_administrador(http, rol, metodo, ruta):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol=rol)
    kwargs = {"json": {"filas": [{"id_talla": 2, "busto_min": 80, "busto_max": 87}]}} if metodo == "put" else {}
    assert getattr(http, metodo)(ruta, **kwargs).status_code == 403


def test_http_admin_guarda_guia_y_ve_calce(http):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol="administrador")
    r = http.put("/api/v1/asesor-talla/guias/5", json={"filas": [{"id_talla": 2, "busto_min": 80, "busto_max": 87}]})
    assert r.status_code == 200
    assert http.get("/api/v1/asesor-talla/calce").status_code == 200
    assert http.delete("/api/v1/asesor-talla/guias/5").status_code == 204
