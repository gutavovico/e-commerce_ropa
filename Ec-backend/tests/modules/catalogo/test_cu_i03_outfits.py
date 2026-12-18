"""CU-I03 · T-04 a T-06: servicio y router de outfits (repositorio simulado).

El aislamiento con RLS real se prueba en `tests/integracion/test_multitenant.py`.
"""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import modules.catalogo.cu_i03_outfits.servicio as servicio
from core.database import get_db
from core.deps import get_current_user, get_optional_current_user
from core.errors import ConflictError, NotFoundError, UnprocessableEntityError
from main import app
from modules.catalogo.cu_i03_outfits.esquemas import LookCuradoIn, RolCategoriaIn
from modules.catalogo.cu_i03_outfits.repositorio import OutfitsRepositorio as Repo
from modules.catalogo.cu_i03_outfits.servicio import OutfitsServicio


def cat(i, nombre, rol=None, padre=None):
    return SimpleNamespace(id_categoria=i, nombre=nombre, rol_outfit=rol, id_categoria_padre=padre)


def prod(i, nombre, categoria, precio="100.00", coleccion=None):
    return SimpleNamespace(id_producto=i, nombre=nombre, id_categoria=categoria, precio_base=Decimal(precio),
                           imagen_url=f"https://img/{i}.jpg", id_coleccion=coleccion)


CATEGORIAS = [cat(1, "Camisas", "superior"), cat(2, "Pantalones", "inferior"), cat(3, "Vestidos", "completa"),
              cat(4, "Chaquetas", "abrigo"), cat(5, "Accesorios"), cat(6, "Blusas de seda", None, padre=1)]


@pytest.fixture
def repo(monkeypatch):
    e = SimpleNamespace(
        categorias=CATEGORIAS,
        productos=[prod(10, "Blusa", 1, "200.00"), prod(11, "Pantalón", 2, "300.00"), prod(12, "Pantalón negro", 2),
                   prod(13, "Vestido", 3), prod(14, "Chaqueta", 4, "500.00"), prod(15, "Collar", 5),
                   prod(16, "Blusa de seda", 6)],
        stock={10, 11, 12, 13, 14, 15, 16},
        compras={frozenset({10, 11}): 2},
        looks=[], bitacora=[], recomendaciones={},
    )
    monkeypatch.setattr(Repo, "categorias", staticmethod(lambda db: e.categorias))
    monkeypatch.setattr(Repo, "categoria", staticmethod(lambda db, i: next((c for c in e.categorias if c.id_categoria == i), None)))
    monkeypatch.setattr(Repo, "productos_activos", staticmethod(
        lambda db, ids=None: [p for p in e.productos if ids is None or p.id_producto in ids]))
    monkeypatch.setattr(Repo, "con_stock", staticmethod(lambda db, ids: {i for i in ids if i in e.stock}))
    monkeypatch.setattr(Repo, "atributos_vigentes", staticmethod(lambda db: {}))
    monkeypatch.setattr(Repo, "compras_conjuntas", staticmethod(lambda db, ids: e.compras))
    monkeypatch.setattr(Repo, "variantes", staticmethod(
        lambda db, ids: {i: [(i * 10 + 1, 3, "M", "Negro"), (i * 10 + 2, 4, "L", "Negro")] for i in ids}))
    monkeypatch.setattr(Repo, "variantes_con_stock", staticmethod(lambda db, vs: {v for v in vs if v % 10 == 1}))
    monkeypatch.setattr(Repo, "looks", staticmethod(lambda db, solo_activos=False: [l for l in e.looks if l.activo or not solo_activos]))
    monkeypatch.setattr(Repo, "look_por_nombre", staticmethod(lambda db, n: next((l for l in e.looks if l.nombre == n), None)))
    monkeypatch.setattr(Repo, "look", staticmethod(lambda db, i: next((l for l in e.looks if l.id_look == i), None)))
    monkeypatch.setattr(servicio.ParametrosEmpresaServicio, "moneda", staticmethod(lambda db: "BOB"))
    monkeypatch.setattr(servicio.ServicioBitacoraAuditoria, "registrar_evento_seguro",
                        classmethod(lambda cls, **k: e.bitacora.append(k)))
    monkeypatch.setattr(servicio.AsesorTallaServicio, "recomendar", staticmethod(
        lambda db, i, c: SimpleNamespace(recomendacion=SimpleNamespace(id_talla=e.recomendaciones[i]) if i in e.recomendaciones else None)))
    return e


# --- Looks de una prenda (T-04) ------------------------------------------------------------------------

def test_ac1_looks_con_prendas_total_y_motivos(repo):
    salida = OutfitsServicio.looks_de(MagicMock(), 10, None)
    primero = salida.looks[0]
    assert [p.id_producto for p in primero.prendas][:2] == [10, 11]
    assert primero.motivos[0] == "Otros clientes las compraron juntas"
    assert primero.total == sum((p.precio for p in primero.prendas), Decimal("0"))
    assert primero.moneda == "BOB"
    assert {p.rol for p in primero.prendas} >= {"superior", "inferior"}


def test_variantes_con_disponibilidad(repo):
    prenda = OutfitsServicio.looks_de(MagicMock(), 10, None).looks[0].prendas[1]
    assert [(v.talla, v.disponible) for v in prenda.variantes] == [("M", True), ("L", False)]


def test_ac7_talla_recomendada_solo_para_clientes(repo):
    repo.recomendaciones = {11: 4}
    visitante = OutfitsServicio.looks_de(MagicMock(), 10, None).looks[0].prendas[1]
    cliente = OutfitsServicio.looks_de(MagicMock(), 10, 7).looks[0].prendas[1]
    assert visitante.id_talla_recomendada is None
    assert cliente.id_talla_recomendada == 4


def test_rol_heredado_del_padre(repo):
    salida = OutfitsServicio.looks_de(MagicMock(), 16, None)  # «Blusas de seda» hereda superior de Camisas
    assert salida.looks and salida.looks[0].prendas[0].rol == "superior"


def test_ac4_categoria_sin_rol_sin_looks(repo):
    assert OutfitsServicio.looks_de(MagicMock(), 15, None).looks == []  # Accesorios sin rol


def test_ac3_prendas_sin_stock_no_entran(repo):
    repo.stock = {10, 12}
    looks = OutfitsServicio.looks_de(MagicMock(), 10, None).looks
    assert all(11 not in [p.id_producto for p in l.prendas] for l in looks)


def test_ac2_look_curado_primero(repo):
    lp = lambda i: SimpleNamespace(id_producto=i)
    repo.looks = [SimpleNamespace(id_look=1, nombre="Oficina", activo=True, prendas=[lp(10), lp(12)])]
    primero = OutfitsServicio.looks_de(MagicMock(), 10, None).looks[0]
    assert primero.curado and primero.nombre == "Oficina"
    assert [p.id_producto for p in primero.prendas] == [10, 12]


def test_curado_con_prenda_sin_stock_no_se_muestra(repo):
    lp = lambda i: SimpleNamespace(id_producto=i)
    repo.looks = [SimpleNamespace(id_look=1, nombre="Oficina", activo=True, prendas=[lp(10), lp(12)])]
    repo.stock = {10, 11}
    assert not any(l.curado for l in OutfitsServicio.looks_de(MagicMock(), 10, None).looks)


def test_prenda_inexistente_404(repo):
    with pytest.raises(NotFoundError):
        OutfitsServicio.looks_de(MagicMock(), 999, None)


# --- Administración (T-05) --------------------------------------------------------------------------

def test_ac8_categorias_con_rol_efectivo_y_cambio(repo):
    cats = {c.id_categoria: c for c in OutfitsServicio.categorias(MagicMock())}
    assert cats[6].rol_outfit is None and cats[6].rol_efectivo == "superior"
    OutfitsServicio.cambiar_rol(MagicMock(), 5, RolCategoriaIn(rol_outfit="accesorio"), 1)
    assert repo.categorias[4].rol_outfit == "accesorio"
    assert repo.bitacora[0]["accion"] == "ROL_CATEGORIA_CAMBIADO"


def test_rol_invalido_422():
    with pytest.raises(Exception):
        RolCategoriaIn(rol_outfit="zapato")


def test_cambiar_rol_categoria_inexistente(repo):
    with pytest.raises(NotFoundError):
        OutfitsServicio.cambiar_rol(MagicMock(), 99, RolCategoriaIn(rol_outfit=None), 1)


@pytest.mark.parametrize("ids", [[10, 16], [10, 15], [10, 99], [10, 10], [14, 15]])
def test_ac9_look_invalido(repo, ids):
    # dos superiores · prenda sin rol · prenda de otra empresa o inexistente · repetida · sin base
    with pytest.raises((UnprocessableEntityError, ValueError)):
        OutfitsServicio._validar(MagicMock(), LookCuradoIn(nombre="X", ids_producto=ids))


def test_ac9_nombre_repetido(repo):
    repo.looks = [SimpleNamespace(id_look=1, nombre="Oficina", activo=True, prendas=[])]
    with pytest.raises(ConflictError):
        OutfitsServicio._validar(MagicMock(), LookCuradoIn(nombre="Oficina", ids_producto=[10, 11]))
    OutfitsServicio._validar(MagicMock(), LookCuradoIn(nombre="Oficina", ids_producto=[10, 11]), id_look=1)  # el mismo


@pytest.mark.parametrize("ids", [[10, 11], [13, 14], [10, 11, 14]])
def test_ac9_looks_validos(repo, ids):
    OutfitsServicio._validar(MagicMock(), LookCuradoIn(nombre="Nuevo", ids_producto=ids))


# --- HTTP (T-06) -------------------------------------------------------------------------------------

@pytest.fixture
def http(repo):
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_optional_current_user] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_http_looks_de_visitante(http):
    r = http.get("/api/v1/outfits/productos/10")
    assert r.status_code == 200
    look = r.json()["looks"][0]
    assert look["total"] == "500.00" or Decimal(look["total"]) > 0
    assert isinstance(look["prendas"][0]["precio"], str)  # Decimal como cadena


@pytest.mark.parametrize("rol", ["cliente", "cajero", "encargado_sucursal"])
@pytest.mark.parametrize("metodo, ruta", [
    ("get", "/api/v1/outfits/admin/categorias"), ("put", "/api/v1/outfits/admin/categorias/1/rol"),
    ("get", "/api/v1/outfits/admin/looks"), ("post", "/api/v1/outfits/admin/looks"),
    ("put", "/api/v1/outfits/admin/looks/1"), ("delete", "/api/v1/outfits/admin/looks/1"),
])
def test_http_ac10_solo_administrador(http, rol, metodo, ruta):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol=rol)
    cuerpo = {"json": {"nombre": "X", "ids_producto": [10, 11], "rol_outfit": None}} if metodo in ("post", "put") else {}
    assert getattr(http, metodo)(ruta, **cuerpo).status_code == 403


def test_http_admin_categorias_y_look_invalido(http):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol="administrador")
    assert http.get("/api/v1/outfits/admin/categorias").status_code == 200
    r = http.post("/api/v1/outfits/admin/looks", json={"nombre": "Malo", "ids_producto": [10, 16]})
    assert r.status_code == 422 and r.json()["code"] == "LOOK_INVALIDO"
