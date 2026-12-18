"""CU-I02 · T-05: medidas del cliente en el perfil (CU04)."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import modules.autenticacion_seguridad.cu04_gestionar_perfil.servicio as servicio_perfil
from core.database import get_db
from core.deps import get_current_user
from main import app
from modules.autenticacion_seguridad.cu04_gestionar_perfil.esquemas import PerfilClienteUpdateIn
from modules.autenticacion_seguridad.cu04_gestionar_perfil.servicio import ServicioPerfilCliente
from modules.autenticacion_seguridad.modelos import ClienteORM, UsuarioORM


def _cliente():
    usuario = UsuarioORM(id_usuario=7, email="elena@fashionstore.com", nombres="Elena", apellidos="Vance",
                         rol="cliente", activo=True, fecha_registro=datetime(2022, 10, 5, tzinfo=timezone.utc))
    usuario.cliente = ClienteORM(id_cliente=7, acepta_marketing=True, busto_cm=90, cintura_cm=70)
    return usuario


@pytest.fixture
def bitacora(monkeypatch):
    eventos = []
    monkeypatch.setattr(servicio_perfil.ServicioBitacoraAuditoria, "registrar_evento_seguro",
                        classmethod(lambda cls, **k: eventos.append(k)))
    return eventos


@pytest.mark.parametrize("campos", [{"altura_cm": 119}, {"altura_cm": 221}, {"busto_cm": 49}, {"cadera_cm": 201}])
def test_ac6_rangos_invalidos(campos):
    with pytest.raises(ValidationError):
        PerfilClienteUpdateIn(**campos)


def test_ac6_guarda_medidas_y_las_devuelve(bitacora):
    usuario = _cliente()
    salida = ServicioPerfilCliente.actualizar_perfil(
        MagicMock(), usuario, PerfilClienteUpdateIn(altura_cm=165, cadera_cm=96)
    )
    assert (salida.altura_cm, salida.busto_cm, salida.cintura_cm, salida.cadera_cm) == (165, 90, 70, 96)


def test_ac12_bitacora_sin_valores(bitacora):
    ServicioPerfilCliente.actualizar_perfil(MagicMock(), _cliente(), PerfilClienteUpdateIn(busto_cm=92))
    (evento,) = bitacora
    assert evento["accion"] == "MEDIDAS_ACTUALIZADAS"
    assert "92" not in repr({k: v for k, v in evento.items() if k != "db"})


def test_sin_medidas_no_registra_evento(bitacora):
    ServicioPerfilCliente.actualizar_perfil(MagicMock(), _cliente(), PerfilClienteUpdateIn(nombres="Elena V."))
    assert bitacora == []


def test_ac6_borrar_medidas(bitacora):
    usuario = _cliente()
    db = MagicMock()
    ServicioPerfilCliente.borrar_medidas(db, usuario)
    c = usuario.cliente
    assert (c.altura_cm, c.busto_cm, c.cintura_cm, c.cadera_cm) == (None, None, None, None)
    assert bitacora[0]["accion"] == "MEDIDAS_BORRADAS"
    assert db.commit.called


def test_http_delete_medidas(bitacora):
    usuario = _cliente()
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_current_user] = lambda: usuario
    try:
        r = TestClient(app).delete("/api/v1/perfil/medidas")
        assert r.status_code == 204
        assert usuario.cliente.busto_cm is None
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("rol", ["administrador", "cajero"])
def test_ac12_otro_rol_no_accede(rol):
    app.dependency_overrides[get_db] = lambda: MagicMock()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id_usuario=1, rol=rol)
    try:
        assert TestClient(app).delete("/api/v1/perfil/medidas").status_code == 403
    finally:
        app.dependency_overrides.clear()
