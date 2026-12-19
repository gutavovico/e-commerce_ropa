"""Pulido 1 · S1/S2: ningún secreto con valor por defecto en el código."""

import asyncio

from fastapi.testclient import TestClient

from core.config import Settings, settings
from core.email_service import email_service
from main import app


def test_sin_variables_los_secretos_quedan_vacios(monkeypatch):
    for k in ("SMTP_PASSWORD", "TAREAS_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    s = Settings(_env_file=None)
    assert s.SMTP_PASSWORD == "" and s.TAREAS_TOKEN == ""


def test_sin_token_las_tareas_responden_401(monkeypatch):
    monkeypatch.setattr(settings, "TAREAS_TOKEN", "")
    c = TestClient(app)
    for url in ("/api/v1/reservas/vencer-expiradas", "/api/v1/lista-deseos/revisar-alertas"):
        assert c.post(url).status_code == 401
        assert c.post(url, headers={"X-Tareas-Token": ""}).status_code == 401


def test_sin_contrasena_smtp_el_correo_va_en_modo_simulador(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "")
    import smtplib
    monkeypatch.setattr(smtplib, "SMTP", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debe conectar")))
    assert asyncio.run(email_service.enviar_codigo_recuperacion("cliente@ejemplo.com", "123456")) is True
