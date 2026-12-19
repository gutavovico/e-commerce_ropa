"""Pruebas de servicio y HTTP de CU-I05 (lista de deseos). Sesión simulada."""

from datetime import datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from core.config import settings
from core.database import get_db
from core.deps import get_current_user
from core.errors import AuthorizationError, NotFoundError, UnprocessableEntityError
from main import app
from modules.catalogo.cu_i05_lista_deseos import servicio
from modules.catalogo.cu_i05_lista_deseos.repositorio import ListaDeseosRepositorio as Repo
from modules.catalogo.cu_i05_lista_deseos.servicio import ListaDeseosServicio, precio_vigente
from modules.catalogo.modelos import ListaDeseoORM

AHORA = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
CLIENTE = SimpleNamespace(id_usuario=7, rol="cliente")


def prod(i, precio="100.00", activo=True, categoria=10):
    return SimpleNamespace(id_producto=i, nombre=f"Prenda {i}", imagen_url=f"/img/{i}.jpg", precio_base=D(precio),
                           activo=activo, id_categoria=categoria)


def fila(i, talla=None, alertas=True, ref="100.00", obs="100.00", con_stock=False, cliente=7):
    return ListaDeseoORM(id_deseo=i, id_cliente=cliente, id_producto=i, id_talla=talla, alertas=alertas,
                         precio_referencia=D(ref), precio_observado=D(obs), con_stock=con_stock, creado_en=AHORA)


@pytest.fixture
def e(monkeypatch):
    e = SimpleNamespace(
        filas=[], productos={1: prod(1), 2: prod(2, "200.00")}, stock={1: {3: 0, 4: 2}, 2: {}},
        promos={}, tallas_prod={1: {3, 4}}, avisos=[], no_registrado=False, cupones=[], padres={10: 5, 5: None},
    )
    monkeypatch.setattr(Repo, "de_cliente", staticmethod(lambda db, c: [f for f in e.filas if f.id_cliente == c]))
    monkeypatch.setattr(Repo, "elemento", staticmethod(
        lambda db, c, p: next((f for f in e.filas if f.id_cliente == c and f.id_producto == p), None)))
    monkeypatch.setattr(Repo, "todos", staticmethod(lambda db: list(e.filas)))
    monkeypatch.setattr(Repo, "quitar", staticmethod(
        lambda db, c, p: e.filas.__setitem__(slice(None), [f for f in e.filas if not (f.id_cliente == c and f.id_producto == p)])))
    monkeypatch.setattr(Repo, "productos", staticmethod(lambda db, ids: {i: e.productos[i] for i in ids if i in e.productos}))
    monkeypatch.setattr(Repo, "tallas", staticmethod(lambda db, ids: {3: "S", 4: "M"}))
    monkeypatch.setattr(Repo, "stock_por_talla", staticmethod(lambda db, ids: {i: e.stock.get(i, {}) for i in ids}))
    monkeypatch.setattr(Repo, "promociones_con_cupon", staticmethod(lambda db: list(e.cupones)))
    monkeypatch.setattr(Repo, "categorias_padre", staticmethod(lambda db: dict(e.padres)))
    monkeypatch.setattr(Repo, "tallas_de_producto", staticmethod(lambda db, p: e.tallas_prod.get(p, set())))
    monkeypatch.setattr(servicio.ProductoDetalleRepositorio, "obtener_promocion_activa",
                        staticmethod(lambda db, p: SimpleNamespace(porcentaje_descuento=e.promos[p]) if p in e.promos else None))
    monkeypatch.setattr(servicio.ParametrosEmpresaServicio, "moneda", staticmethod(lambda db: "BOB"))

    def exigir(db, u):
        if u.rol != "cliente" or e.no_registrado:
            raise AuthorizationError("No registrado.", code="CLIENTE_NO_REGISTRADO")
    monkeypatch.setattr(servicio.TenantServicio, "exigir_cliente_en_tenant", staticmethod(exigir))
    from modules.sincronizacion.avisos_cliente.servicio import AvisosServicio
    monkeypatch.setattr(AvisosServicio, "crear", staticmethod(lambda db, **kw: e.avisos.append(kw)))
    return e


def db_simulada(e):
    db = MagicMock()

    def add(f):
        f.creado_en = AHORA
        e.filas.append(f)
    db.add.side_effect = add
    return db


def test_precio_vigente_aplica_la_promocion_como_el_detalle(e):
    assert precio_vigente(MagicMock(), prod(1, "199.99")) == D("199.99")
    e.promos[1] = D("15")
    assert precio_vigente(MagicMock(), prod(1, "199.99")) == D("169.99")  # 30.00 de descuento redondeado


def test_ac1_anadir_guarda_precio_y_stock_actuales(e):
    db = db_simulada(e)
    out = ListaDeseosServicio.guardar(db, CLIENTE, 1, 3)
    (f,) = e.filas
    assert (f.precio_referencia, f.precio_observado, f.con_stock, f.alertas) == (D("100.00"), D("100.00"), False, True)
    assert out.talla == "S" and out.con_stock is False and out.moneda == "BOB"
    assert db.commit.called


def test_ac1_cambiar_talla_reinicia_el_estado_de_stock(e):
    db = db_simulada(e)
    ListaDeseosServicio.guardar(db, CLIENTE, 1, 3)
    ListaDeseosServicio.guardar(db, CLIENTE, 1, 4)
    assert len(e.filas) == 1 and e.filas[0].id_talla == 4 and e.filas[0].con_stock is True


def test_talla_ajena_422_y_prenda_inexistente_404(e):
    with pytest.raises(UnprocessableEntityError):
        ListaDeseosServicio.guardar(db_simulada(e), CLIENTE, 1, 99)
    with pytest.raises(NotFoundError):
        ListaDeseosServicio.guardar(db_simulada(e), CLIENTE, 50, None)
    e.productos[3] = prod(3, activo=False)
    with pytest.raises(NotFoundError):
        ListaDeseosServicio.guardar(db_simulada(e), CLIENTE, 3, None)


def test_ac2_quitar_es_idempotente(e):
    e.filas = [fila(1)]
    ListaDeseosServicio.quitar(MagicMock(), CLIENTE, 1)
    ListaDeseosServicio.quitar(MagicMock(), CLIENTE, 1)
    assert e.filas == []


def test_ac3_lista_con_precio_actual_y_sin_prendas_archivadas(e):
    e.filas = [fila(1, talla=4, ref="120.00"), fila(2), fila(3)]
    e.productos[3] = prod(3, activo=False)
    e.promos[1] = D("10")
    out = ListaDeseosServicio.lista(MagicMock(), CLIENTE)
    assert [i.id_producto for i in out.items] == [1, 2]
    assert (out.items[0].precio_referencia, out.items[0].precio_actual, out.items[0].con_stock) == (D("120.00"), D("90.00"), True)
    assert out.items[1].con_stock is False and out.alertas_activas is True
    assert ListaDeseosServicio.ids(MagicMock(), CLIENTE) == [1, 2, 3]


def test_ac3_lista_vacia(e):
    out = ListaDeseosServicio.lista(MagicMock(), CLIENTE)
    assert out.items == [] and out.alertas_activas is True


def test_ac6_alertas_por_prenda_y_todas(e):
    e.filas = [fila(1), fila(2)]
    assert ListaDeseosServicio.alertas(MagicMock(), CLIENTE, 1, False).alertas is False
    assert ListaDeseosServicio.lista(MagicMock(), CLIENTE).alertas_activas is True
    assert ListaDeseosServicio.alertas_todas(MagicMock(), CLIENTE, False).alertas_activas is False
    assert all(not f.alertas for f in e.filas)
    with pytest.raises(NotFoundError):
        ListaDeseosServicio.alertas(MagicMock(), CLIENTE, 9, True)


def test_ac7_cliente_no_registrado_403(e):
    e.no_registrado = True
    with pytest.raises(AuthorizationError):
        ListaDeseosServicio.lista(MagicMock(), CLIENTE)


def test_ac4_ac5_revision_avisa_stock_y_precio_y_no_duplica(e):
    e.filas = [fila(1, talla=4, con_stock=False), fila(2, obs="200.00", con_stock=False)]
    e.promos[2] = D("25")  # 200 -> 150
    c = ListaDeseosServicio.revisar_empresa(MagicMock())
    assert c == {"revisados": 2, "avisos_stock": 1, "avisos_precio": 1, "avisos_promocion": 0}
    tipos = sorted(a["tipo"] for a in e.avisos)
    assert tipos == ["deseo_precio", "deseo_stock"]
    precio = next(a for a in e.avisos if a["tipo"] == "deseo_precio")
    assert "200" in precio["mensaje"] and "150" in precio["mensaje"] and "€" not in precio["mensaje"]
    assert "en tu talla" in next(a for a in e.avisos if a["tipo"] == "deseo_stock")["mensaje"]
    # segunda pasada: nada nuevo (AC-9)
    assert ListaDeseosServicio.revisar_empresa(MagicMock()) == {"revisados": 2, "avisos_stock": 0, "avisos_precio": 0, "avisos_promocion": 0}
    assert len(e.avisos) == 2


def test_ac6_revision_sin_alertas_no_avisa_pero_actualiza(e):
    e.filas = [fila(1, talla=4, alertas=False)]
    ListaDeseosServicio.revisar_empresa(MagicMock())
    assert e.avisos == [] and e.filas[0].con_stock is True


def cupon(i, alcance="global", categoria=None, producto=None, tipo="porcentaje", valor="20.00", codigo=" navidad "):
    return {"id_promocion": i, "nombre": f"Promo {i}", "codigo_cupon": codigo, "tipo_descuento": tipo,
            "valor_descuento": D(valor), "fecha_fin": datetime(2027, 1, 1, 3, 59, tzinfo=timezone.utc),
            "alcance": alcance, "id_categoria": categoria, "id_producto": producto}


def test_r9_promocion_con_cupon_avisa_una_vez_por_promocion_y_prenda(e):
    e.filas = [fila(1, con_stock=True), fila(2, con_stock=True)]
    e.stock = {1: {3: 1}, 2: {3: 1}}
    e.cupones = [cupon(30, alcance="categoria", categoria=5), cupon(31, alcance="producto", producto=2,
                                                                     tipo="monto_fijo", valor="50.00", codigo="X50")]
    c = ListaDeseosServicio.revisar_empresa(MagicMock())
    assert c["avisos_promocion"] == 3  # categoría padre alcanza a las dos; la de producto solo a la 2
    m1 = next(a["mensaje"] for a in e.avisos if "Prenda 1" in a["mensaje"])
    assert m1 == "«Prenda 1» tiene un 20 % de descuento hasta el 31/12/2026 con el cupón NAVIDAD al pagar."
    assert any("50" in a["mensaje"] and "X50" in a["mensaje"] for a in e.avisos)
    assert all(a["tipo"] == "deseo_promocion" for a in e.avisos)
    assert e.filas[1].promociones_avisadas == [30, 31]
    assert ListaDeseosServicio.revisar_empresa(MagicMock())["avisos_promocion"] == 0
    e.cupones.append(cupon(32))  # una promoción nueva sí avisa
    assert ListaDeseosServicio.revisar_empresa(MagicMock())["avisos_promocion"] == 2


def test_r9_sin_alertas_no_avisa_ni_anota_y_otra_categoria_no_aplica(e):
    e.filas = [fila(1, alertas=False), fila(2)]
    e.productos[2] = prod(2, "200.00", categoria=99)
    e.cupones = [cupon(30, alcance="categoria", categoria=5)]
    assert ListaDeseosServicio.revisar_empresa(MagicMock())["avisos_promocion"] == 0
    assert not e.filas[0].promociones_avisadas


# --- HTTP ----------------------------------------------------------------------------------------

@pytest.fixture
def http(e):
    app.dependency_overrides[get_db] = lambda: db_simulada(e)
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_http_401_visitante(http):
    assert http.get("/api/v1/lista-deseos").status_code == 401


@pytest.mark.parametrize("rol", ["administrador", "encargado_sucursal", "cajero"])
def test_http_403_empleados(http, rol):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol=rol)
    assert http.get("/api/v1/lista-deseos/ids").status_code == 403


def test_http_flujo_del_cliente(http, e):
    app.dependency_overrides[get_current_user] = lambda: CLIENTE
    r = http.put("/api/v1/lista-deseos/1", json={"id_talla": 3})
    assert r.status_code == 200, r.text
    assert r.json()["precio_actual"] == "100.00"  # Decimal como cadena
    assert http.get("/api/v1/lista-deseos/ids").json() == [1]
    assert http.patch("/api/v1/lista-deseos/1/alertas", json={"alertas": False}).json()["alertas"] is False
    assert http.patch("/api/v1/lista-deseos/alertas", json={"alertas": True}).json() == {"alertas_activas": True}
    assert http.put("/api/v1/lista-deseos/1", json={"id_talla": 99}).status_code == 422
    assert http.delete("/api/v1/lista-deseos/1").status_code == 204
    assert http.get("/api/v1/lista-deseos").json()["items"] == []


def test_http_revision_exige_token(http, monkeypatch):
    monkeypatch.setattr(settings, "TAREAS_TOKEN", "secreto-de-prueba")
    assert http.post("/api/v1/lista-deseos/revisar-alertas").status_code == 401
    assert http.post("/api/v1/lista-deseos/revisar-alertas", headers={"X-Tareas-Token": "otro"}).status_code == 401
    r = http.post("/api/v1/lista-deseos/revisar-alertas", headers={"X-Tareas-Token": "secreto-de-prueba"})
    assert r.status_code == 200 and r.json() == {"empresas": 0, "revisados": 0, "avisos_stock": 0, "avisos_precio": 0,
                                           "avisos_promocion": 0}
