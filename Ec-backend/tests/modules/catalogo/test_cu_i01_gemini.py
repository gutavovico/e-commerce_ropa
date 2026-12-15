"""CU-I01 · T-06: `GeminiService.extraer_atributos_visuales` con la API simulada."""

import base64
import io
import json
import logging

import pytest

import integrations.gemini_service as modulo
from integrations.gemini_service import GeminiService, IANoDisponibleError
from modules.catalogo.cu_i01_busqueda_visual.vocabulario import VOCABULARIO, normalizar_atributos

IMAGEN = b"\xff\xd8\xffBYTES-DE-LA-FOTO-DEL-CLIENTE"


def respuesta_gemini(atributos: dict) -> io.BytesIO:
    cuerpo = {"candidates": [{"content": {"parts": [{"text": json.dumps(atributos)}]}}]}
    return io.BytesIO(json.dumps(cuerpo).encode("utf-8"))


def test_sin_clave_devuelve_none_sin_llamar(monkeypatch):  # AC-6 / V4
    monkeypatch.setattr(modulo.urllib.request, "urlopen", lambda *a, **k: pytest.fail("no debe llamar"))
    assert GeminiService(api_key="").extraer_atributos_visuales(IMAGEN, "image/jpeg", VOCABULARIO) is None


def test_envia_imagen_esquema_y_clave_en_cabecera(monkeypatch):
    enviado = {}

    def urlopen(req, timeout):
        enviado["url"] = req.full_url
        enviado["clave"] = req.get_header("X-goog-api-key")
        enviado["cuerpo"] = json.loads(req.data)
        enviado["timeout"] = timeout
        return respuesta_gemini({"es_prenda": True, "tipo_prenda": "vestido"})

    monkeypatch.setattr(modulo.urllib.request, "urlopen", urlopen)
    resultado = GeminiService(api_key="clave-x").extraer_atributos_visuales(IMAGEN, "image/png", VOCABULARIO)

    assert resultado == {"es_prenda": True, "tipo_prenda": "vestido"}
    assert "key=" not in enviado["url"]
    assert enviado["clave"] == "clave-x"
    assert enviado["timeout"] <= 15
    partes = enviado["cuerpo"]["contents"][0]["parts"]
    assert partes[0]["inline_data"] == {"mime_type": "image/png", "data": base64.b64encode(IMAGEN).decode()}
    esquema = enviado["cuerpo"]["generationConfig"]["responseSchema"]["properties"]
    assert esquema["tipo_prenda"]["enum"] == list(VOCABULARIO["tipo_prenda"])
    assert esquema["colores_secundarios"]["items"]["enum"] == list(VOCABULARIO["color_dominante"])


def test_valores_fuera_de_vocabulario_quedan_nulos_al_normalizar(monkeypatch):
    monkeypatch.setattr(
        modulo.urllib.request,
        "urlopen",
        lambda req, timeout: respuesta_gemini({"es_prenda": True, "tipo_prenda": "kimono", "largo": "midi"}),
    )
    crudo = GeminiService(api_key="k").extraer_atributos_visuales(IMAGEN, "image/jpeg", VOCABULARIO)
    atributos = normalizar_atributos(crudo)
    assert atributos["tipo_prenda"] is None
    assert atributos["largo"] == "midi"


def test_si_falla_el_principal_usa_el_de_respaldo(monkeypatch):
    llamadas = []

    def urlopen(req, timeout):
        llamadas.append(req.full_url)
        if len(llamadas) == 1:
            raise TimeoutError()
        return respuesta_gemini({"es_prenda": False})

    monkeypatch.setattr(modulo.urllib.request, "urlopen", urlopen)
    resultado = GeminiService(api_key="k").extraer_atributos_visuales(IMAGEN, "image/jpeg", VOCABULARIO)
    assert resultado == {"es_prenda": False}
    assert llamadas == [GeminiService.GEMINI_API_URL, GeminiService.GEMINI_FALLBACK_API_URL]


def test_si_fallan_ambos_lanza_ia_no_disponible_sin_registrar_la_imagen(monkeypatch, caplog):  # AC-6, V3
    def urlopen(req, timeout):
        raise TimeoutError("timed out")

    monkeypatch.setattr(modulo.urllib.request, "urlopen", urlopen)
    with caplog.at_level(logging.DEBUG), pytest.raises(IANoDisponibleError):
        GeminiService(api_key="k").extraer_atributos_visuales(IMAGEN, "image/jpeg", VOCABULARIO)
    registro = caplog.text
    assert "BYTES-DE-LA-FOTO" not in registro
    assert base64.b64encode(IMAGEN).decode()[:20] not in registro


def test_formato_inesperado_cuenta_como_fallo(monkeypatch):
    monkeypatch.setattr(
        modulo.urllib.request, "urlopen", lambda req, timeout: respuesta_gemini({"tipo_prenda": "vestido"})
    )
    with pytest.raises(IANoDisponibleError):
        GeminiService(api_key="k").extraer_atributos_visuales(IMAGEN, "image/jpeg", VOCABULARIO)
