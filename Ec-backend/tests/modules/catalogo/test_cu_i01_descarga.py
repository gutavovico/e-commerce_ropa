"""CU-I01 · T-05: descarga segura de `imagen_url` (riesgo SSRF del plan)."""

import io
import urllib.error

import pytest

from modules.catalogo.cu_i01_busqueda_visual.descarga import (
    MAX_BYTES,
    DescargaError,
    _RedireccionValidada,
    descargar_imagen,
    validar_url,
)

PUBLICA = lambda host: ["151.101.2.208"]  # noqa: E731


class Respuesta(io.BytesIO):
    def __init__(self, contenido: bytes, tipo: str) -> None:
        super().__init__(contenido)
        self.headers = {"Content-Type": tipo}


def abridor_con(contenido: bytes, tipo: str = "image/jpeg"):
    def abrir(peticion, timeout):
        assert timeout == 10
        return Respuesta(contenido, tipo)

    return abrir


def test_rechaza_http():
    with pytest.raises(DescargaError, match="https"):
        validar_url("http://images.unsplash.com/foto.jpg", PUBLICA)


def test_rechaza_url_relativa():
    with pytest.raises(DescargaError, match="https"):
        validar_url("/assets/foto.jpg", PUBLICA)


@pytest.mark.parametrize(
    "ip", ["127.0.0.1", "10.0.0.5", "192.168.1.10", "172.16.0.1", "169.254.169.254", "::1", "fd00::1", "0.0.0.0"]
)
def test_rechaza_direcciones_no_publicas(ip):
    with pytest.raises(DescargaError, match="no pública"):
        validar_url("https://interno.ejemplo/foto.jpg", lambda host: [ip])


def test_rechaza_si_alguna_resolucion_es_privada():
    with pytest.raises(DescargaError):
        validar_url("https://mixto.ejemplo/foto.jpg", lambda host: ["151.101.2.208", "10.0.0.1"])


def test_redireccion_a_host_privado_se_rechaza():
    manejador = _RedireccionValidada(lambda host: ["10.0.0.9"] if host == "interno" else ["151.101.2.208"])
    with pytest.raises(DescargaError):
        manejador.redirect_request(None, None, 302, "Found", {}, "https://interno/secreto")


def test_acepta_https_publica():
    contenido, tipo = descargar_imagen("https://images.unsplash.com/foto", PUBLICA, abridor_con(b"\xff\xd8jpeg"))
    assert contenido == b"\xff\xd8jpeg"
    assert tipo == "image/jpeg"


def test_rechaza_content_type_no_imagen():
    with pytest.raises(DescargaError, match="JPEG, PNG o WebP"):
        descargar_imagen("https://x.ejemplo/a", PUBLICA, abridor_con(b"<html>", "text/html; charset=utf-8"))


def test_rechaza_mas_de_5_mb():
    with pytest.raises(DescargaError, match="5 MB"):
        descargar_imagen("https://x.ejemplo/a", PUBLICA, abridor_con(b"0" * (MAX_BYTES + 1)))


def test_error_http_da_motivo_legible():
    def abrir(peticion, timeout):
        raise urllib.error.HTTPError("https://x.ejemplo/a", 404, "Not Found", {}, None)

    with pytest.raises(DescargaError, match="404"):
        descargar_imagen("https://x.ejemplo/a", PUBLICA, abrir)


def test_timeout_da_motivo_legible():
    def abrir(peticion, timeout):
        raise TimeoutError()

    with pytest.raises(DescargaError, match="tiempo agotado"):
        descargar_imagen("https://x.ejemplo/a", PUBLICA, abrir)


def test_url_absoluta_completa_rutas_relativas_de_la_web():
    from modules.catalogo.cu_i01_busqueda_visual.descarga import url_absoluta

    web = "https://fashionstorefront.vercel.app/"
    assert url_absoluta("/ar/camiseta.png", web) == "https://fashionstorefront.vercel.app/ar/camiseta.png"
    assert url_absoluta("https://images.unsplash.com/x", web) == "https://images.unsplash.com/x"
    assert url_absoluta("//otro.host/x.png", web) == "//otro.host/x.png"   # luego la rechaza validar_url
