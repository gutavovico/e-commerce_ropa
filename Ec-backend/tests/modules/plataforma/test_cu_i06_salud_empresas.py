"""CU-I06 · T-03: servicio y HTTP del panel de salud, con repositorio simulado."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from core.database import get_db
from core.deps import get_current_user
from core.errors import NotFoundError
from main import app
from modules.plataforma.cu_i06_salud_empresas import servicio
from modules.plataforma.cu_i06_salud_empresas.repositorio import SaludEmpresasRepositorio as Repo
from modules.plataforma.cu_i06_salud_empresas.servicio import SaludEmpresasServicio

HOY = date(2026, 12, 19)  # sábado
AHORA = datetime(2026, 12, 19, 16, 0, tzinfo=timezone.utc)


def susc(estado="activa", vence=HOY + timedelta(days=60), plan="Profesional", precio="300.00", max_suc=5, max_emp=None):
    return {"estado": estado, "fecha_inicio": date(2026, 1, 1), "fecha_vencimiento": vence, "plan": plan,
            "precio_mensual": D(precio), "max_sucursales_activas": max_suc, "max_empleados": max_emp}


@pytest.fixture
def e(monkeypatch):
    e = SimpleNamespace(
        empresas=[
            {"id_tenant": 1, "codigo": "sana", "nombre": "Sana", "estado": "activa", "creado_en": AHORA - timedelta(days=400)},
            {"id_tenant": 2, "codigo": "dormida", "nombre": "Dormida", "estado": "activa", "creado_en": AHORA - timedelta(days=400)},
            {"id_tenant": 3, "codigo": "nueva", "nombre": "Nueva", "estado": "activa", "creado_en": AHORA - timedelta(days=5)},
            {"id_tenant": 4, "codigo": "baja", "nombre": "De baja", "estado": "baja", "creado_en": AHORA - timedelta(days=400)},
        ],
        ventas={1: (12, D("1500.00")), 4: (3, D("10.00"))}, previas={1: (10, D("1000.00")), 2: (8, D("900.00"))},
        accesos={1: AHORA - timedelta(hours=3), 3: AHORA - timedelta(days=1)},
        eventos={1: 40, 3: 2},
        suscripciones={1: susc(), 2: susc(vence=HOY + timedelta(days=10), plan="Básico", precio="100.00", max_suc=1),
                       3: susc(estado="prueba", precio="0.00", max_suc=2), 4: susc(precio="999.00")},
        uso={1: {"sucursales": 2, "empleados": 6}, 2: {"sucursales": 1, "empleados": 2}, 3: {"sucursales": 1}},
        semanas={date(2026, 12, 14): (4, D("400.00"))},
    )
    monkeypatch.setattr(servicio, "hoy", lambda: HOY)
    monkeypatch.setattr(servicio, "ahora", lambda: AHORA)
    monkeypatch.setattr(Repo, "empresas", staticmethod(lambda db: e.empresas))
    monkeypatch.setattr(Repo, "ventas_en", staticmethod(lambda db, desde, hasta: e.ventas if hasta.date() > HOY else e.previas))
    monkeypatch.setattr(Repo, "ultimo_acceso_personal", staticmethod(lambda db: e.accesos))
    monkeypatch.setattr(Repo, "eventos_desde", staticmethod(lambda db, desde: e.eventos))
    monkeypatch.setattr(Repo, "suscripciones", staticmethod(lambda db: e.suscripciones))
    monkeypatch.setattr(Repo, "uso", staticmethod(lambda db: e.uso))
    monkeypatch.setattr(Repo, "ventas_semanales", staticmethod(lambda db, t, desde: e.semanas))
    monkeypatch.setattr(Repo, "moneda", staticmethod(lambda db, t: "USD" if t == 2 else None))
    return e


def test_ac1_orden_de_peor_a_mejor_con_semaforo_y_motivos(e):
    p = SaludEmpresasServicio.panel(MagicMock())
    assert [x.codigo for x in p.empresas] == ["dormida", "nueva", "sana", "baja"]
    dormida = p.empresas[0]
    assert dormida.semaforo == "riesgo"
    assert "Sin ventas pagadas en los últimos 30 días" in dormida.motivos
    assert "La suscripción vence en 10 días" in dormida.motivos
    assert p.empresas[2].puntaje == 100 and p.empresas[2].semaforo == "sana"


def test_ac6_baja_no_puntua_y_nueva_no_se_penaliza(e):
    p = SaludEmpresasServicio.panel(MagicMock())
    baja = next(x for x in p.empresas if x.codigo == "baja")
    assert (baja.puntaje, baja.semaforo, baja.oportunidad_plan) == (None, "baja", False)
    nueva = next(x for x in p.empresas if x.codigo == "nueva")
    assert nueva.es_nueva and nueva.componentes["comercial"] == 35


def test_ac3_oportunidad_de_plan_con_limites_reales(e):
    p = {x.codigo: x for x in SaludEmpresasServicio.panel(MagicMock()).empresas}
    assert p["dormida"].oportunidad_plan is True      # 1 de 1 sucursales
    assert p["sana"].oportunidad_plan is False         # 2 de 5; empleados sin límite
    assert [u.model_dump() for u in p["sana"].uso_plan] == [
        {"recurso": "sucursales", "uso": 2, "limite": 5, "oportunidad": False},
        {"recurso": "empleados", "uso": 6, "limite": None, "oportunidad": False}]


def test_ac4_resumen_ingreso_vencimientos_y_conteos(e):
    r = SaludEmpresasServicio.panel(MagicMock()).resumen
    assert r.por_semaforo == {"sana": 2, "observacion": 0, "riesgo": 1, "baja": 1}
    assert r.ingreso_mensual_estimado == D("400.00")  # 300 + 100 + 0; la empresa de baja no suma
    assert (r.vencen_15_dias, r.oportunidades_plan, r.moneda) == (1, 1, "BOB")
    assert (r.ventas_30, r.ventas_30_previos) == (12, 18)  # sin la empresa de baja


def test_ac5_detalle_con_8_semanas_y_moneda_de_la_empresa(e):
    d = SaludEmpresasServicio.detalle(MagicMock(), 2)
    assert d.moneda == "USD"
    assert [s.semana for s in d.ventas_semanales][-1] == date(2026, 12, 14)
    assert len(d.ventas_semanales) == 8 and d.ventas_semanales[0].semana == date(2026, 10, 26)
    assert (d.ventas_semanales[-1].ventas, d.ventas_semanales[0].ventas) == (4, 0)
    assert d.senales.dias_sin_acceso is None and d.senales.dias_para_vencer == 10
    with pytest.raises(NotFoundError):
        SaludEmpresasServicio.detalle(MagicMock(), 99)


# --- HTTP ----------------------------------------------------------------------------------------

@pytest.fixture
def http(e):
    app.dependency_overrides[get_db] = lambda: MagicMock()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_http_401_sin_sesion(http):
    assert http.get("/api/v1/plataforma/salud").status_code == 401


@pytest.mark.parametrize("rol", ["administrador", "encargado_sucursal", "cajero", "cliente"])
def test_ac7_http_403_otros_roles(http, rol):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol=rol, password_hash="")
    assert http.get("/api/v1/plataforma/salud").status_code == 403
    assert http.get("/api/v1/plataforma/salud/1").status_code == 403


def test_http_super_administrador_importes_como_cadena(http):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol="super_administrador",
                                                                         password_hash="")
    r = http.get("/api/v1/plataforma/salud")
    assert r.status_code == 200, r.text
    assert r.json()["resumen"]["ingreso_mensual_estimado"] == "400.00"
    d = http.get("/api/v1/plataforma/salud/1")
    assert d.status_code == 200 and d.json()["ventas_semanales"][-1]["monto"] == "400.00"
    assert http.get("/api/v1/plataforma/salud/99").status_code == 404
