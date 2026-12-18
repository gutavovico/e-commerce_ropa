"""Pruebas de servicio y HTTP de CU-I04 (reposición y transferencias). Sesión simulada."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from core.database import get_db
from core.deps import get_current_user
from core.errors import AuthorizationError
from main import app
from modules.gestion_operativa.cu24_inventario_stock.errores import OrigenBajoMinimoError
from modules.gestion_operativa.cu24_inventario_stock.esquemas import ComprobanteTransferenciaOut
from modules.gestion_operativa.cu_i04_reposicion import servicio
from modules.gestion_operativa.cu_i04_reposicion.esquemas import AprobarTransferenciaIn
from modules.gestion_operativa.cu_i04_reposicion.repositorio import FilaInventario, ReposicionRepositorio as Repo
from modules.gestion_operativa.cu_i04_reposicion.servicio import ReposicionServicio


def inv(suc, var, disp, minimo=2, temp=1, prod=None):
    return FilaInventario(
        id_sucursal=suc, sucursal=f"Sucursal {suc}", id_variante=var, id_producto=prod or var * 10,
        sku=f"SKU-{var}", producto=f"Prenda {var}", talla="M", color="Negro", id_temporada=temp,
        disponible=disp, stock_minimo=minimo,
    )


ADMIN = SimpleNamespace(id_usuario=1, rol="administrador", id_sucursal=None)
ENCARGADO = SimpleNamespace(id_usuario=2, rol="encargado_sucursal", id_sucursal=1)


@pytest.fixture
def datos(monkeypatch):
    e = SimpleNamespace(
        inventario=[inv(1, 10, 1), inv(2, 10, 1), inv(3, 10, 12), inv(4, 10, 8), inv(3, 20, 50)],
        vendidas={(1, 10): 30, (2, 10): 15, (3, 20): 300},
        predicciones={(1, 100): (25, "2027-01")},
        eventos=[],
    )
    monkeypatch.setattr(Repo, "inventario", staticmethod(lambda db: e.inventario))
    monkeypatch.setattr(Repo, "vendidas", staticmethod(lambda db, v: e.vendidas))
    monkeypatch.setattr(Repo, "predicciones", staticmethod(lambda db: e.predicciones))
    monkeypatch.setattr(
        servicio.SucursalesEmpleadoServicio, "autorizadas",
        staticmethod(lambda u: None if u.rol == "administrador" else frozenset({1})),
    )
    monkeypatch.setattr(
        servicio.ServicioBitacoraAuditoria, "registrar_evento_seguro",
        classmethod(lambda cls, **kw: e.eventos.append(kw)),
    )
    return e


def test_ac1_ac2_reposicion_con_cobertura_y_prediccion(datos):
    res = ReposicionServicio.calcular(MagicMock(), ADMIN, 30, 14)
    primera = res.reposicion[0]
    assert (primera.id_sucursal, primera.id_variante) == (1, 10)
    assert primera.ventas_diarias == Decimal("1") and primera.cobertura_dias == Decimal("1.00")
    assert primera.sugerido == 13
    assert primera.prediccion_ml.demanda_esperada == 25
    assert res.reposicion[1].prediccion_ml is None  # sin predicción no se inventa nada


def test_ac3_transferencias_con_motivo_de_numeros_reales(datos):
    t = ReposicionServicio.calcular(MagicMock(), ADMIN, 30, 14).transferencias
    assert [(x.id_sucursal_origen, x.id_sucursal_destino, x.cantidad) for x in t] == [(3, 1, 10), (4, 2, 6)]
    assert "Origen: 12 uds, mínimo 2, 0 vendidas (sin movimiento)" in t[0].motivo
    assert "objetivo 14 días" in t[0].motivo


def test_ac6_encargado_solo_ve_lo_que_toca_sus_sucursales(datos):
    res = ReposicionServicio.calcular(MagicMock(), ENCARGADO, 30, 14)
    assert {r.id_sucursal for r in res.reposicion} == {1}
    # ve la transferencia que le llega aunque el origen sea otra sucursal
    assert [(t.id_sucursal_origen, t.id_sucursal_destino) for t in res.transferencias] == [(3, 1)]
    assert res.transferencias[0].puede_aprobar is False  # le llega, pero la aprueba quien entrega


def test_ac6_encargado_del_origen_puede_aprobar_y_el_administrador_siempre(datos):
    datos.inventario = [inv(1, 10, 12), inv(2, 10, 0)]
    datos.vendidas = {}
    (t,) = ReposicionServicio.calcular(MagicMock(), ENCARGADO, 30, 14).transferencias
    assert (t.id_sucursal_origen, t.puede_aprobar) == (1, True)
    assert all(x.puede_aprobar for x in ReposicionServicio.calcular(MagicMock(), ADMIN, 30, 14).transferencias)


def test_ac6_encargado_no_puede_pedir_otra_sucursal(datos):
    with pytest.raises(AuthorizationError):
        ReposicionServicio.calcular(MagicMock(), ENCARGADO, 30, 14, id_sucursal=3)


def test_filtro_por_sucursal_del_administrador(datos):
    res = ReposicionServicio.calcular(MagicMock(), ADMIN, 30, 14, id_sucursal=2)
    assert {r.id_sucursal for r in res.reposicion} == {2}
    assert [(t.id_sucursal_origen, t.id_sucursal_destino) for t in res.transferencias] == [(4, 2)]


def test_ac9_sin_riesgo_listas_vacias(datos):
    datos.inventario = [inv(1, 10, 50)]
    res = ReposicionServicio.calcular(MagicMock(), ADMIN, 30, 14)
    assert res.reposicion == [] and res.transferencias == []


def _comprobante():
    from datetime import datetime, timezone
    return ComprobanteTransferenciaOut(
        mensaje="ok", id_sucursal_origen=3, id_sucursal_destino=1, id_variante=10, sku="SKU-10",
        cantidad_transferida=10, saldo_origen_nuevo=2, saldo_destino_nuevo=11,
        fecha=datetime.now(timezone.utc),
    )


def test_ac4_aprobar_usa_cu24_respetando_minimo_y_registra_bitacora(datos, monkeypatch):
    llamadas = []

    def transferir(self, db, payload, usuario, **kw):
        llamadas.append((payload, kw))
        return _comprobante()

    monkeypatch.setattr(servicio.ServicioGestionInventario, "transferir_mercaderia", transferir)
    db = MagicMock()
    datos_in = AprobarTransferenciaIn(
        id_sucursal_origen=3, id_sucursal_destino=1, id_variante=10, id_temporada=1, cantidad=10
    )
    c = ReposicionServicio.aprobar(db, ADMIN, datos_in)
    payload, kw = llamadas[0]
    assert kw == {"respetar_minimo": True, "confirmar": False}
    assert payload.id_temporada == 1 and payload.motivo == "Reposición sugerida (CU-I04)"
    assert datos.eventos[0]["accion"] == "TRANSFERENCIA_SUGERIDA_APROBADA"
    assert db.commit.called and c.saldo_origen_nuevo == 2


def test_ac5_aprobar_bajo_minimo_no_confirma(datos, monkeypatch):
    def transferir(self, db, payload, usuario, **kw):
        raise OrigenBajoMinimoError(disponible=3, stock_minimo=2, solicitado=10)

    monkeypatch.setattr(servicio.ServicioGestionInventario, "transferir_mercaderia", transferir)
    db = MagicMock()
    with pytest.raises(OrigenBajoMinimoError):
        ReposicionServicio.aprobar(db, ADMIN, AprobarTransferenciaIn(
            id_sucursal_origen=3, id_sucursal_destino=1, id_variante=10, id_temporada=1, cantidad=10
        ))
    assert not db.commit.called and datos.eventos == []


def test_ac7_csv(datos):
    texto = ReposicionServicio.csv(MagicMock(), ADMIN, 30, 14)
    lineas = texto.strip().splitlines()
    assert lineas[0].startswith("sucursal;sku;producto") and "vendidas_30_dias" in lineas[0]
    assert lineas[1].startswith("Sucursal 1;SKU-10;Prenda 10;M;Negro;1;2;30;")


# --- HTTP ----------------------------------------------------------------------------------------

@pytest.fixture
def http(datos):
    app.dependency_overrides[get_db] = lambda: MagicMock()
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.parametrize("rol", ["cliente", "cajero"])
@pytest.mark.parametrize("metodo, ruta", [
    ("get", "/api/v1/reposicion"), ("get", "/api/v1/reposicion/csv"), ("post", "/api/v1/reposicion/transferencias"),
])
def test_http_403_cajero_y_cliente(http, rol, metodo, ruta):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=9, rol=rol, id_sucursal=1)
    cuerpo = {"json": {"id_sucursal_origen": 3, "id_sucursal_destino": 1, "id_variante": 10,
                       "id_temporada": 1, "cantidad": 1}} if metodo == "post" else {}
    assert getattr(http, metodo)(ruta, **cuerpo).status_code == 403


def test_http_401_sin_token(http):
    assert http.get("/api/v1/reposicion").status_code == 401


@pytest.mark.parametrize("query", ["ventana=6", "ventana=91", "objetivo=6", "objetivo=61", "id_sucursal=0"])
def test_http_422_parametros_fuera_de_rango(http, query):
    app.dependency_overrides[get_current_user] = lambda: ADMIN
    assert http.get(f"/api/v1/reposicion?{query}").status_code == 422


def test_http_get_payload_y_csv(http):
    app.dependency_overrides[get_current_user] = lambda: ADMIN
    r = http.get("/api/v1/reposicion?ventana=30&objetivo=14")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["ventana"] == 30 and cuerpo["objetivo"] == 14
    assert cuerpo["reposicion"][0]["cobertura_dias"] == "1.00"  # Decimal como cadena
    assert cuerpo["transferencias"][0]["motivo"]
    c = http.get("/api/v1/reposicion/csv")
    assert c.status_code == 200 and c.headers["content-type"].startswith("text/csv")
    assert "attachment" in c.headers["content-disposition"]


def test_http_encargado_sucursal_ajena_403(http):
    app.dependency_overrides[get_current_user] = lambda: ENCARGADO
    assert http.get("/api/v1/reposicion?id_sucursal=3").status_code == 403


def test_http_post_misma_sucursal_422(http):
    app.dependency_overrides[get_current_user] = lambda: ADMIN
    r = http.post("/api/v1/reposicion/transferencias", json={
        "id_sucursal_origen": 1, "id_sucursal_destino": 1, "id_variante": 10, "id_temporada": 1, "cantidad": 1})
    assert r.status_code == 422


def test_temporadas_de_una_sucursal_se_suman_y_la_transferencia_ya_hecha_desaparece(datos):
    """Fila vacía en la temporada 1 + 3 uds recibidas en la temporada 5: ya no hay déficit (fallo de la prueba manual)."""
    datos.inventario = [inv(1, 10, 4, minimo=0, temp=5), inv(4, 10, 0, minimo=2, temp=1), inv(4, 10, 3, minimo=0, temp=5)]
    datos.vendidas = {}
    res = ReposicionServicio.calcular(MagicMock(), ADMIN, 30, 14)
    assert res.reposicion == [] and res.transferencias == []


def test_origen_con_dos_temporadas_sale_de_la_fila_con_mas_stock(datos):
    datos.inventario = [inv(1, 10, 0, minimo=2), inv(3, 10, 2, minimo=0, temp=1), inv(3, 10, 6, minimo=1, temp=5)]
    datos.vendidas = {}
    (t,) = ReposicionServicio.calcular(MagicMock(), ADMIN, 30, 14).transferencias
    assert (t.id_sucursal_origen, t.id_temporada, t.cantidad) == (3, 5, 3)
