"""Descarga segura de la imagen de una prenda para indexarla (CU-I01, riesgo SSRF del `plan.md`).

`imagen_url` la escribe el administrador, y el servidor la descarga: sin controles, podría apuntar a la
red interna de Render o a metadatos de la nube. Reglas:
- solo `https`;
- el host debe resolver únicamente a direcciones públicas (ni privadas, ni loopback, ni link-local,
  ni reservadas); se vuelve a comprobar en cada redirección (máximo 3);
- timeout de 10 s, máximo 5 MB y `Content-Type` JPEG, PNG o WebP.

Riesgo residual anotado: `urllib` vuelve a resolver el nombre al conectar (rebinding de DNS entre la
comprobación y la conexión). Para imágenes de catálogo escritas por un administrador autenticado se
acepta.
"""

import ipaddress
import socket
import urllib.error
import urllib.request
from typing import Callable, List, Tuple
from urllib.parse import urlsplit

TIPOS_IMAGEN = ("image/jpeg", "image/png", "image/webp")
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT_SEGUNDOS = 10
MAX_REDIRECCIONES = 3

Resolutor = Callable[[str], List[str]]


class DescargaError(Exception):
    """La imagen no se pudo descargar; `motivo` es apto para mostrarse al administrador."""

    def __init__(self, motivo: str) -> None:
        super().__init__(motivo)
        self.motivo = motivo


def _resolver(host: str) -> List[str]:
    try:
        return [info[4][0] for info in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)]
    except socket.gaierror as exc:
        raise DescargaError("No se pudo resolver el dominio de la imagen.") from exc


def validar_url(url: str, resolver: Resolutor = _resolver) -> None:
    """Lanza `DescargaError` si la URL no es `https` o su host no es exclusivamente público."""
    partes = urlsplit(url or "")
    if partes.scheme != "https" or not partes.hostname:
        raise DescargaError("La imagen debe ser una URL https absoluta.")
    direcciones = resolver(partes.hostname)
    if not direcciones:
        raise DescargaError("No se pudo resolver el dominio de la imagen.")
    for direccion in direcciones:
        ip = ipaddress.ip_address(direccion.split("%")[0])
        if not ip.is_global or ip.is_multicast:
            raise DescargaError("La URL de la imagen apunta a una dirección no pública.")


class _RedireccionValidada(urllib.request.HTTPRedirectHandler):
    max_redirections = MAX_REDIRECCIONES

    def __init__(self, resolver: Resolutor) -> None:
        super().__init__()
        self._resolver = resolver

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401 (API de urllib)
        validar_url(newurl, self._resolver)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def url_absoluta(url: str, origen_web: str) -> str:
    """Completa una ruta relativa de la web (`/ar/x.png`) con el origen público; el resto, sin cambios.
    La URL resultante pasa por las mismas comprobaciones que cualquier otra."""
    if url and url.startswith("/") and not url.startswith("//"):
        return origen_web.rstrip("/") + url
    return url


def descargar_imagen(
    url: str,
    resolver: Resolutor = _resolver,
    abridor: Callable[..., object] = None,
) -> Tuple[bytes, str]:
    """Devuelve `(bytes, tipo MIME)` de la imagen o lanza `DescargaError`."""
    validar_url(url, resolver)
    if abridor is None:
        abridor = urllib.request.build_opener(_RedireccionValidada(resolver)).open

    peticion = urllib.request.Request(url, headers={"User-Agent": "FashionStore-indexador/1.0"})
    try:
        with abridor(peticion, timeout=TIMEOUT_SEGUNDOS) as respuesta:
            tipo = (respuesta.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            if tipo not in TIPOS_IMAGEN:
                raise DescargaError("La URL no devuelve una imagen JPEG, PNG o WebP.")
            contenido = respuesta.read(MAX_BYTES + 1)
    except DescargaError:
        raise
    except urllib.error.HTTPError as exc:
        raise DescargaError(f"El servidor de la imagen respondió {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise DescargaError("No se pudo descargar la imagen (sin respuesta o tiempo agotado).") from exc

    if len(contenido) > MAX_BYTES:
        raise DescargaError("La imagen supera 5 MB.")
    if not contenido:
        raise DescargaError("La imagen está vacía.")
    return contenido, tipo
