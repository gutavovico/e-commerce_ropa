"""CU-I01 · T-07 a T-09: servicios y router de la búsqueda visual (sesión, Gemini y plan simulados).

El aislamiento real entre empresas (AC-8) y el plan para visitantes con RLS se prueban en
`tests/integracion/test_multitenant.py`.
"""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import modules.catalogo.cu_i01_busqueda_visual.servicio as servicio
from core.database import get_db
from core.deps import get_current_user, get_optional_current_user
from core.errors import (
    AuthorizationError,
    BadGatewayError,
    NotFoundError,
    ServiceUnavailableError,
    TooManyRequestsError,
    UnprocessableEntityError,
)
from core.limite_frecuencia import LimiteFrecuencia
from integrations.gemini_service import IANoDisponibleError
from main import app
from modules.catalogo.cu_i01_busqueda_visual.esquemas import AtributosVisualesIn
from modules.catalogo.cu_i01_busqueda_visual.repositorio import (
    BusquedaVisualRepositorio,
    IndiceVisualRepositorio,
)
from modules.catalogo.cu_i01_busqueda_visual.servicio import (
    BusquedaVisualServicio,
    IndiceVisualServicio,
    tipo_de_imagen,
)

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 100
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"0" * 100

VESTIDO_ROJO = {
    "es_prenda": True, "tipo_prenda": "vestido", "color_dominante": "rojo", "colores_secundarios": ["blanco"],
    "estampado": "floral", "largo": "midi", "silueta": "evase", "manga": "globo", "escote": "v", "tejido": "gasa",
}


def producto(id_producto, nombre="Vestido", imagen="https://img/1.jpg", precio="890.00"):
    return SimpleNamespace(id_producto=id_producto, nombre=nombre, imagen_url=imagen, precio_base=Decimal(precio))


def fila(**atributos):
    base = {a: None for a in ("tipo_prenda", "color_dominante", "estampado", "largo", "silueta", "manga",
                              "escote", "tejido")}
    base.update(colores_secundarios=[], estado="indexado", origen="ia", motivo_fallo=None,
                imagen_url_indexada="https://img/1.jpg")
    base.update(atributos)
    return SimpleNamespace(**base)


class GeminiFalso:
    def __init__(self, respuesta=None, error=None, api_key="clave"):
        self.api_key = api_key
        self.respuesta = respuesta
        self.error = error
        self.llamadas = 0

    def extraer_atributos_visuales(self, imagen, mime, vocabulario, maximo):
        self.llamadas += 1
        if self.error:
            raise self.error
        return self.respuesta


@pytest.fixture
def entorno(monkeypatch):
    """Plan válido, moneda BOB, límites limpios y repositorio con dos prendas indexadas."""
    estado = SimpleNamespace(gemini=GeminiFalso(VESTIDO_ROJO), bitacora=[], validar=[])
    monkeypatch.setattr(servicio, "_gemini", lambda: estado.gemini)
    monkeypatch.setattr(servicio.SuscripcionServicio, "validar",
                        staticmethod(lambda db, **k: estado.validar.append(k)))
    monkeypatch.setattr(servicio.ParametrosEmpresaServicio, "moneda", staticmethod(lambda db: "BOB"))
    monkeypatch.setattr(servicio.ServicioBitacoraAuditoria, "registrar_evento_seguro",
                        classmethod(lambda cls, **k: estado.bitacora.append(k)))
    monkeypatch.setattr(servicio, "limite_por_cliente", LimiteFrecuencia(10, 60))
    monkeypatch.setattr(servicio, "limite_por_empresa", LimiteFrecuencia(60, 60))
    monkeypatch.setattr(BusquedaVisualRepositorio, "prendas_indexadas", staticmethod(lambda db: [
        (producto(1, "Vestido Rosalía"), fila(**{k: v for k, v in VESTIDO_ROJO.items() if k != "es_prenda"})),
        (producto(2, "Falda roja"), fila(tipo_prenda="falda", color_dominante="rojo", estampado="floral")),
        (producto(3, "Vestido negro midi"), fila(tipo_prenda="vestido", color_dominante="negro", largo="midi")),  # 40
    ]))
    monkeypatch.setattr(BusquedaVisualRepositorio, "stock_por_sucursal", staticmethod(
        lambda db, ids: {1: [(10, "Equipetrol", 2), (11, "Centro", 0)]}
    ))
    return estado


# --- Firma del archivo -----------------------------------------------------------------------------

@pytest.mark.parametrize("contenido, mime", [(JPEG, "image/jpeg"), (PNG, "image/png"), (WEBP, "image/webp"),
                                             (b"GIF89a....", None), (b"<html>", None)])
def test_tipo_de_imagen_por_firma(contenido, mime):
    assert tipo_de_imagen(contenido) == mime


# --- Búsqueda (T-07) -------------------------------------------------------------------------------

def test_ac1_ac2_devuelve_prendas_ordenadas_con_atributos_y_stock(entorno):
    salida = BusquedaVisualServicio.buscar(MagicMock(), JPEG, "web", id_usuario=5)

    assert salida.atributos_reconocidos.tipo_prenda == "vestido"
    assert [r.id_producto for r in salida.resultados] == [1, 3]   # la falda queda en 39 (AC-4)
    primero = salida.resultados[0]
    assert primero.puntuacion == 100
    assert primero.precio == Decimal("890.00") and primero.moneda == "BOB"
    assert primero.disponible is True
    assert [(s.nombre, s.cantidad) for s in primero.sucursales] == [("Equipetrol", 2), ("Centro", 0)]
    assert salida.resultados[1].disponible is False and salida.resultados[1].sucursales == []


def test_ac1_como_maximo_12_resultados(entorno, monkeypatch):
    monkeypatch.setattr(BusquedaVisualRepositorio, "prendas_indexadas", staticmethod(
        lambda db: [(producto(i), fila(tipo_prenda="vestido", color_dominante="rojo")) for i in range(1, 30)]
    ))
    assert len(BusquedaVisualServicio.buscar(MagicMock(), JPEG, "web").resultados) == 12


def test_ac3_sin_prenda_reconocible(entorno):
    entorno.gemini.respuesta = {"es_prenda": False}
    with pytest.raises(UnprocessableEntityError) as exc:
        BusquedaVisualServicio.buscar(MagicMock(), JPEG, "web")
    assert exc.value.code == "PRENDA_NO_RECONOCIDA"


def test_ac4_sin_coincidencias_lista_vacia_con_atributos(entorno):
    entorno.gemini.respuesta = {"es_prenda": True, "tipo_prenda": "abrigo", "color_dominante": "verde"}
    salida = BusquedaVisualServicio.buscar(MagicMock(), JPEG, "movil")
    assert salida.resultados == []
    assert salida.atributos_reconocidos.tipo_prenda == "abrigo"


@pytest.mark.parametrize("archivo", [b"no es imagen", JPEG + b"0" * (5 * 1024 * 1024)], ids=["no_imagen", "mas_de_5mb"])
def test_ac5_archivo_no_valido_sin_llamar_a_gemini(entorno, archivo):
    with pytest.raises(UnprocessableEntityError) as exc:
        BusquedaVisualServicio.buscar(MagicMock(), archivo, "web")
    assert exc.value.code == "IMAGEN_NO_VALIDA"
    assert entorno.gemini.llamadas == 0


def test_ac6_gemini_falla_502(entorno):
    entorno.gemini.error = IANoDisponibleError("x")
    with pytest.raises(BadGatewayError) as exc:
        BusquedaVisualServicio.buscar(MagicMock(), JPEG, "web")
    assert exc.value.code == "IA_NO_DISPONIBLE"


def test_ac6_sin_clave_503(entorno):
    entorno.gemini.api_key = ""
    with pytest.raises(ServiceUnavailableError) as exc:
        BusquedaVisualServicio.buscar(MagicMock(), JPEG, "web")
    assert exc.value.code == "BUSQUEDA_VISUAL_NO_DISPONIBLE"


def test_ac7_plan_sin_funcionalidad_403_antes_de_gemini(entorno, monkeypatch):
    def validar(db, **k):
        raise AuthorizationError("sin plan", code="FUNCIONALIDAD_NO_INCLUIDA")

    monkeypatch.setattr(servicio.SuscripcionServicio, "validar", staticmethod(validar))
    with pytest.raises(AuthorizationError):
        BusquedaVisualServicio.buscar(MagicMock(), JPEG, "web")  # visitante: sin usuario (D1)
    assert entorno.gemini.llamadas == 0


def test_valida_la_funcionalidad_busqueda_visual(entorno):
    BusquedaVisualServicio.buscar(MagicMock(), JPEG, "web")
    assert entorno.validar == [{"funcionalidad": "busqueda_visual"}]


def test_ac9_bitacora_sin_imagen_ni_atributos(entorno):
    BusquedaVisualServicio.buscar(MagicMock(), JPEG, "movil", id_usuario=5, direccion_ip="1.2.3.4")
    (evento,) = entorno.bitacora
    assert evento["accion"] == "BUSQUEDA_VISUAL"
    assert evento["payload_nuevo"] == {"canal": "movil", "resultados": 2}
    assert "JPEG" not in repr(evento) and "vestido" not in repr(evento)


def test_ac10_limite_por_cliente(entorno):
    db = MagicMock()
    for _ in range(10):
        BusquedaVisualServicio.comprobar_limite(db, "ip:1.1.1.1")
    with pytest.raises(TooManyRequestsError) as exc:
        BusquedaVisualServicio.comprobar_limite(db, "ip:1.1.1.1")
    assert exc.value.code == "DEMASIADAS_BUSQUEDAS"
    BusquedaVisualServicio.comprobar_limite(db, "ip:2.2.2.2")  # otra clave sigue pudiendo


def test_ac10_limite_por_empresa_aunque_cambie_la_ip(entorno, monkeypatch):
    monkeypatch.setattr(servicio, "tenant_actual", lambda db: 7)
    monkeypatch.setattr(servicio, "limite_por_empresa", LimiteFrecuencia(3, 60))
    for i in range(3):
        BusquedaVisualServicio.comprobar_limite(MagicMock(), f"ip:falsa-{i}")
    with pytest.raises(TooManyRequestsError):
        BusquedaVisualServicio.comprobar_limite(MagicMock(), "ip:falsa-99")


def test_estado(entorno, monkeypatch):
    assert BusquedaVisualServicio.estado(MagicMock()).disponible is True
    entorno.gemini.api_key = ""
    assert BusquedaVisualServicio.estado(MagicMock()).motivo == "SIN_IA"

    def validar(db, **k):
        raise AuthorizationError("x")

    monkeypatch.setattr(servicio.SuscripcionServicio, "validar", staticmethod(validar))
    assert BusquedaVisualServicio.estado(MagicMock()).model_dump() == {"disponible": False, "motivo": "PLAN"}


# --- Índice (T-08) ---------------------------------------------------------------------------------

@pytest.fixture
def indice(entorno, monkeypatch):
    guardadas = {}

    def guardar(db, id_producto, imagen_url, atributos, motivo=None, origen="ia", confirmar=True):
        guardadas[id_producto] = dict(imagen=imagen_url, atributos=atributos, motivo=motivo, origen=origen)
        return fila(**{k: v for k, v in (atributos or {}).items()}, origen=origen)

    monkeypatch.setattr(IndiceVisualServicio, "_guardar", staticmethod(guardar))
    monkeypatch.setattr(IndiceVisualRepositorio, "contar_pendientes", staticmethod(lambda db, f=False: 4))
    entorno.guardadas = guardadas
    return entorno


def test_ac11_indexa_lote_e_informa_fallos(indice, monkeypatch):
    lote = [(producto(1, imagen="https://ok/1"), None), (producto(2, imagen="https://roto/2"), None),
            (producto(3, imagen="https://ok/3"), None)]
    monkeypatch.setattr(IndiceVisualRepositorio, "pendientes", staticmethod(lambda db, limite, f=False: lote))

    def descargar(url):
        if "roto" in url:
            raise servicio.DescargaError("El servidor de la imagen respondió 404.")
        return JPEG, "image/jpeg"

    monkeypatch.setattr(servicio, "descargar_imagen", descargar)
    salida = IndiceVisualServicio.indexar(MagicMock())

    assert salida.indexadas == 2
    assert [(f.id_producto, f.motivo) for f in salida.fallidas] == [(2, "El servidor de la imagen respondió 404.")]
    assert salida.pendientes_restantes == 4
    assert indice.guardadas[1]["atributos"]["tipo_prenda"] == "vestido"
    assert indice.guardadas[1]["imagen"] == "https://ok/1"
    assert indice.guardadas[2]["atributos"] is None   # queda fallida con su motivo


def test_ac11_si_gemini_no_responde_corta_el_lote_sin_marcar_fallida(indice, monkeypatch):
    monkeypatch.setattr(IndiceVisualRepositorio, "pendientes",
                        staticmethod(lambda db, limite, f=False: [(producto(1), None), (producto(2), None)]))
    monkeypatch.setattr(servicio, "descargar_imagen", lambda url: (JPEG, "image/jpeg"))
    indice.gemini.error = IANoDisponibleError("x")
    salida = IndiceVisualServicio.indexar(MagicMock())
    assert salida.indexadas == 0 and len(salida.fallidas) == 1
    assert indice.guardadas == {}   # sigue pendiente
    assert indice.gemini.llamadas == 1


def test_ac11_sin_clave_503(indice):
    indice.gemini.api_key = ""
    with pytest.raises(ServiceUnavailableError):
        IndiceVisualServicio.indexar(MagicMock())


def test_ac12_imagen_cambiada_aparece_como_pendiente(entorno, monkeypatch):
    monkeypatch.setattr(IndiceVisualRepositorio, "listar", staticmethod(lambda db: [
        (producto(1, imagen="https://img/nueva.jpg"), fila(tipo_prenda="vestido")),   # imagen cambió
        (producto(2), fila(tipo_prenda="falda")),
        (producto(3), None),
    ]))
    estados = {p.id_producto: p.estado for p in IndiceVisualServicio.listar(MagicMock())}
    assert estados == {1: "pendiente", 2: "indexado", 3: "pendiente"}
    assert [p.id_producto for p in IndiceVisualServicio.listar(MagicMock(), "pendiente")] == [1, 3]


def test_ac13_correccion_manual_fija_la_imagen_vigente(indice, monkeypatch):
    monkeypatch.setattr(IndiceVisualRepositorio, "producto_activo",
                        staticmethod(lambda db, i: producto(i, imagen="https://img/7.jpg")))
    salida = IndiceVisualServicio.corregir(MagicMock(), 7, AtributosVisualesIn(tipo_prenda="Blusa", largo="corto"))
    assert salida.origen == "manual" and salida.estado == "indexado"
    assert indice.guardadas[7]["origen"] == "manual"
    assert indice.guardadas[7]["imagen"] == "https://img/7.jpg"
    assert indice.guardadas[7]["atributos"]["tipo_prenda"] == "blusa"


def test_ac13_prenda_inexistente_404(indice, monkeypatch):
    monkeypatch.setattr(IndiceVisualRepositorio, "producto_activo", staticmethod(lambda db, i: None))
    with pytest.raises(NotFoundError):
        IndiceVisualServicio.corregir(MagicMock(), 99, AtributosVisualesIn())


@pytest.mark.parametrize("datos", [{"tipo_prenda": "kimono"}, {"colores_secundarios": ["rojo", "fucsia"]},
                                   {"colores_secundarios": ["rojo", "azul", "verde", "negro"]}])
def test_ac13_valores_fuera_de_vocabulario_rechazados(datos):
    with pytest.raises(ValueError):
        AtributosVisualesIn(**datos)


# --- HTTP (T-09) -----------------------------------------------------------------------------------

@pytest.fixture
def http(entorno):
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_optional_current_user] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_http_busqueda_de_visitante(http, entorno):
    r = http.post("/api/v1/busqueda-visual", files={"foto": ("f.jpg", JPEG, "image/jpeg")}, data={"canal": "movil"},
                  headers={"X-Forwarded-For": "200.87.1.1, 10.0.0.1"})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["resultados"][0]["precio"] == "890.00"   # Decimal como cadena
    assert cuerpo["resultados"][0]["coincidencias"][0] == "tipo_prenda"
    assert entorno.bitacora[0]["direccion_ip"] == "200.87.1.1"


def test_http_ac5_archivo_no_valido_422(http):
    r = http.post("/api/v1/busqueda-visual", files={"foto": ("f.txt", b"hola", "text/plain")})
    assert r.status_code == 422 and r.json()["code"] == "IMAGEN_NO_VALIDA"


def test_http_ac10_429(http):
    for _ in range(10):
        http.post("/api/v1/busqueda-visual", files={"foto": ("f.jpg", JPEG, "image/jpeg")},
                  headers={"X-Forwarded-For": "9.9.9.9"})
    r = http.post("/api/v1/busqueda-visual", files={"foto": ("f.jpg", JPEG, "image/jpeg")},
                  headers={"X-Forwarded-For": "9.9.9.9"})
    assert r.status_code == 429 and r.json()["code"] == "DEMASIADAS_BUSQUEDAS"


def test_http_ac6_502(http, entorno):
    entorno.gemini.error = IANoDisponibleError("x")
    r = http.post("/api/v1/busqueda-visual", files={"foto": ("f.jpg", JPEG, "image/jpeg")})
    assert r.status_code == 502


@pytest.mark.parametrize("rol", ["cliente", "cajero", "encargado_sucursal"])
@pytest.mark.parametrize("metodo, ruta", [("get", "/api/v1/busqueda-visual/indice"),
                                          ("post", "/api/v1/busqueda-visual/indice"),
                                          ("put", "/api/v1/busqueda-visual/indice/1")])
def test_http_ac14_indice_solo_administrador(http, rol, metodo, ruta):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol=rol)
    r = getattr(http, metodo)(ruta, **({"json": {}} if metodo == "put" else {}))
    assert r.status_code == 403


def test_http_estado(http):
    r = http.get("/api/v1/busqueda-visual/estado")
    assert r.status_code == 200 and r.json() == {"disponible": True, "motivo": None}
