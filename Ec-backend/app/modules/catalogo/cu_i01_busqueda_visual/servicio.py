"""Servicios de CU-I01 · Búsqueda visual por foto.

`BusquedaVisualServicio` atiende al cliente o visitante; `IndiceVisualServicio`, al administrador que
prepara el índice. Spec y diseño: `.specs/changes/CU-I01-busqueda-visual/`.
"""

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from core.config import settings
from core.errors import (
    AuthorizationError,
    BadGatewayError,
    NotFoundError,
    ServiceUnavailableError,
    TooManyRequestsError,
    UnprocessableEntityError,
)
from core.limite_frecuencia import LimiteFrecuencia
from core.tenant import tenant_actual
from integrations.gemini_service import GeminiService, IANoDisponibleError
from modules.catalogo.modelos import AtributosVisualesProductoORM
from modules.plataforma.cu11_parametros_empresa.servicio import ParametrosEmpresaServicio
from modules.plataforma.cu12_validar_suscripcion.servicio import SuscripcionServicio
from modules.seguridad.cu30_bitacora.servicio import ServicioBitacoraAuditoria

from .descarga import DescargaError, descargar_imagen, url_absoluta
from .esquemas import (
    AtributosVisuales,
    AtributosVisualesIn,
    BusquedaVisualOut,
    EstadoBusquedaVisualOut,
    FalloIndexacionOut,
    IndexacionOut,
    PrendaIndiceOut,
    ResultadoVisualOut,
    SucursalStockOut,
)
from .puntuacion import ordenar, puntuar
from .repositorio import BusquedaVisualRepositorio, IndiceVisualRepositorio
from .vocabulario import (
    ATRIBUTOS,
    MAX_COLORES_SECUNDARIOS,
    PUNTUACION_MINIMA,
    VOCABULARIO,
    normalizar_atributos,
)

logger = logging.getLogger("fashionstore.busqueda_visual")

FUNCIONALIDAD = "busqueda_visual"
MAX_BYTES_FOTO = 5 * 1024 * 1024
MAX_RESULTADOS = 12
LOTE_INDEXACION = 10

# AC-10: por cliente o IP. El límite por empresa no es parte de la spec: protege el costo de Gemini
# aunque se falsifique `X-Forwarded-For` (ver tasks.md, T-07).
limite_por_cliente = LimiteFrecuencia(maximo=10, ventana_segundos=60)
limite_por_empresa = LimiteFrecuencia(maximo=60, ventana_segundos=60)

FIRMAS_IMAGEN = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
)


def tipo_de_imagen(contenido: bytes) -> Optional[str]:
    """MIME por la firma del archivo (no por lo que declare el cliente)."""
    for firma, mime in FIRMAS_IMAGEN:
        if contenido.startswith(firma):
            return mime
    if len(contenido) >= 12 and contenido[:4] == b"RIFF" and contenido[8:12] == b"WEBP":
        return "image/webp"
    return None


def _gemini() -> GeminiService:
    return GeminiService()


def _atributos_de_fila(fila: AtributosVisualesProductoORM) -> Dict[str, Any]:
    datos = {a: getattr(fila, a) for a in ATRIBUTOS}
    datos["colores_secundarios"] = list(fila.colores_secundarios or [])
    return datos


class BusquedaVisualServicio:
    @staticmethod
    def estado(db: Session) -> EstadoBusquedaVisualOut:
        """Si la interfaz debe ofrecer la búsqueda visual en esta empresa (AC-7, V4)."""
        try:
            SuscripcionServicio.validar(db, funcionalidad=FUNCIONALIDAD)
        except AuthorizationError:
            return EstadoBusquedaVisualOut(disponible=False, motivo="PLAN")
        if not _gemini().api_key:
            return EstadoBusquedaVisualOut(disponible=False, motivo="SIN_IA")
        return EstadoBusquedaVisualOut(disponible=True)

    @staticmethod
    def comprobar_limite(db: Session, clave_cliente: str) -> None:
        """AC-10. Se llama antes de leer el archivo; 429 si se superó el límite."""
        empresa = tenant_actual(db)
        if not limite_por_cliente.permitir(clave_cliente) or (
            empresa is not None and not limite_por_empresa.permitir(f"empresa:{empresa}")
        ):
            raise TooManyRequestsError(
                "Has hecho demasiadas búsquedas por foto. Espera un minuto e inténtalo de nuevo.",
                code="DEMASIADAS_BUSQUEDAS",
            )

    @staticmethod
    def buscar(
        db: Session,
        foto: bytes,
        canal: str,
        id_usuario: Optional[int] = None,
        usuario_nombre: Optional[str] = None,
        direccion_ip: Optional[str] = None,
    ) -> BusquedaVisualOut:
        # AC-7, también para visitantes (D1). Sin empresa en contexto, `validar` responde TENANT_REQUERIDO.
        SuscripcionServicio.validar(db, funcionalidad=FUNCIONALIDAD)

        gemini = _gemini()
        if not gemini.api_key:  # V4
            raise ServiceUnavailableError(
                "La búsqueda por foto no está disponible en este momento.",
                code="BUSQUEDA_VISUAL_NO_DISPONIBLE",
            )

        mime = tipo_de_imagen(foto)  # AC-5: antes de llamar a Gemini
        if len(foto) > MAX_BYTES_FOTO or mime is None:
            raise UnprocessableEntityError(
                "La foto debe ser JPEG, PNG o WebP y pesar como máximo 5 MB.", code="IMAGEN_NO_VALIDA"
            )

        try:
            crudo = gemini.extraer_atributos_visuales(foto, mime, VOCABULARIO, MAX_COLORES_SECUNDARIOS)
        except IANoDisponibleError as exc:  # AC-6
            raise BadGatewayError(
                "El servicio de reconocimiento de imágenes no respondió. Inténtalo de nuevo.",
                code="IA_NO_DISPONIBLE",
            ) from exc
        # V3: la foto solo vive en memoria durante esta petición; no se guarda ni se registra.

        atributos = normalizar_atributos(crudo or {})
        if not (crudo or {}).get("es_prenda") or atributos["tipo_prenda"] is None:  # AC-3
            raise UnprocessableEntityError(
                "No reconocimos una prenda en la foto. Prueba con otra donde la prenda se vea completa y "
                "con buena luz.",
                code="PRENDA_NO_RECONOCIDA",
            )

        puntuadas: List[Dict[str, Any]] = []
        for producto, fila in BusquedaVisualRepositorio.prendas_indexadas(db):
            puntos, coincidencias = puntuar(atributos, _atributos_de_fila(fila))
            if puntos >= PUNTUACION_MINIMA:  # AC-4
                puntuadas.append({
                    "id_producto": producto.id_producto,
                    "puntuacion": puntos,
                    "coincidencias": coincidencias,
                    "producto": producto,
                })
        mejores = ordenar(puntuadas)[:MAX_RESULTADOS]

        stock = BusquedaVisualRepositorio.stock_por_sucursal(db, [r["id_producto"] for r in mejores])
        moneda = ParametrosEmpresaServicio.moneda(db)
        resultados = []
        for r in mejores:
            producto = r["producto"]
            sucursales = [
                SucursalStockOut(id_sucursal=i, nombre=n, cantidad=c)
                for i, n, c in stock.get(producto.id_producto, [])
            ]
            resultados.append(ResultadoVisualOut(
                id_producto=producto.id_producto,
                nombre=producto.nombre,
                precio=producto.precio_base,
                moneda=moneda,
                imagen_url=producto.imagen_url,
                puntuacion=r["puntuacion"],
                coincidencias=r["coincidencias"],
                disponible=any(s.cantidad > 0 for s in sucursales),
                sucursales=sucursales,
            ))

        ServicioBitacoraAuditoria.registrar_evento_seguro(  # AC-9: sin imagen ni atributos
            id_usuario=id_usuario,
            usuario_nombre=usuario_nombre,
            accion="BUSQUEDA_VISUAL",
            tabla_modulo="catalogo.busqueda_visual",
            direccion_ip=direccion_ip,
            payload_nuevo={"canal": canal, "resultados": len(resultados)},
            db=db,
        )
        db.commit()
        return BusquedaVisualOut(atributos_reconocidos=AtributosVisuales(**atributos), resultados=resultados)


class IndiceVisualServicio:
    @staticmethod
    def listar(db: Session, estado: Optional[str] = None) -> List[PrendaIndiceOut]:
        salida = []
        for producto, fila in IndiceVisualRepositorio.listar(db):
            if fila is None or fila.imagen_url_indexada != producto.imagen_url:
                estado_prenda, origen, atributos, motivo = "pendiente", None, None, None
            else:
                estado_prenda, origen, motivo = fila.estado, fila.origen, fila.motivo_fallo
                atributos = AtributosVisuales(**_atributos_de_fila(fila)) if fila.estado == "indexado" else None
            if estado and estado != estado_prenda:
                continue
            salida.append(PrendaIndiceOut(
                id_producto=producto.id_producto,
                nombre=producto.nombre,
                imagen_url=producto.imagen_url,
                estado=estado_prenda,
                origen=origen,
                atributos=atributos,
                motivo_fallo=motivo,
            ))
        return salida

    @staticmethod
    def indexar(db: Session, incluir_fallidas: bool = False) -> IndexacionOut:
        """AC-11. Hasta `LOTE_INDEXACION` prendas por llamada. Las llamadas externas (descarga y
        Gemini) se hacen sin transacción abierta; cada prenda se guarda en su propia transacción."""
        gemini = _gemini()
        if not gemini.api_key:
            raise ServiceUnavailableError(
                "Configura la clave de IA para indexar el catálogo.", code="BUSQUEDA_VISUAL_NO_DISPONIBLE"
            )
        SuscripcionServicio.validar(db, funcionalidad=FUNCIONALIDAD)

        lote = [
            (p.id_producto, p.imagen_url)
            for p, _ in IndiceVisualRepositorio.pendientes(db, LOTE_INDEXACION, incluir_fallidas)
        ]
        db.commit()  # cierra la lectura antes de las llamadas externas

        indexadas = 0
        fallidas: List[FalloIndexacionOut] = []
        for id_producto, imagen_url in lote:
            try:
                contenido, mime = descargar_imagen(url_absoluta(imagen_url, settings.URL_WEB_PUBLICA))
                crudo = gemini.extraer_atributos_visuales(contenido, mime, VOCABULARIO, MAX_COLORES_SECUNDARIOS)
            except DescargaError as exc:
                IndiceVisualServicio._guardar(db, id_producto, imagen_url, None, motivo=exc.motivo)
                fallidas.append(FalloIndexacionOut(id_producto=id_producto, motivo=exc.motivo))
                continue
            except IANoDisponibleError:
                # La prenda queda pendiente (sin fila nueva) y se corta el lote: si Gemini no responde,
                # seguir solo gastaría tiempo.
                fallidas.append(FalloIndexacionOut(
                    id_producto=id_producto, motivo="El servicio de IA no respondió; se reintentará."
                ))
                break

            atributos = normalizar_atributos(crudo or {})
            if not (crudo or {}).get("es_prenda") or atributos["tipo_prenda"] is None:
                motivo = "La imagen no muestra una prenda reconocible."
                IndiceVisualServicio._guardar(db, id_producto, imagen_url, None, motivo=motivo)
                fallidas.append(FalloIndexacionOut(id_producto=id_producto, motivo=motivo))
                continue

            IndiceVisualServicio._guardar(db, id_producto, imagen_url, atributos)
            indexadas += 1

        pendientes = IndiceVisualRepositorio.contar_pendientes(db, incluir_fallidas)
        db.commit()
        return IndexacionOut(indexadas=indexadas, fallidas=fallidas, pendientes_restantes=pendientes)

    @staticmethod
    def corregir(db: Session, id_producto: int, datos: AtributosVisualesIn) -> PrendaIndiceOut:
        """AC-13: corrección manual; la fija a la imagen vigente para que la IA no la pise."""
        producto = IndiceVisualRepositorio.producto_activo(db, id_producto)
        if producto is None:
            raise NotFoundError(f"La prenda #{id_producto} no existe o no está activa.", code="PRODUCTO_NO_ENCONTRADO")
        fila = IndiceVisualServicio._guardar(
            db, id_producto, producto.imagen_url, datos.model_dump(), origen="manual", confirmar=False
        )
        salida = PrendaIndiceOut(
            id_producto=producto.id_producto,
            nombre=producto.nombre,
            imagen_url=producto.imagen_url,
            estado="indexado",
            origen="manual",
            atributos=AtributosVisuales(**_atributos_de_fila(fila)),
        )
        db.commit()
        return salida

    @staticmethod
    def _guardar(
        db: Session,
        id_producto: int,
        imagen_url: Optional[str],
        atributos: Optional[Dict[str, Any]],
        motivo: Optional[str] = None,
        origen: str = "ia",
        confirmar: bool = True,
    ) -> AtributosVisualesProductoORM:
        """Crea o reemplaza la fila de la prenda. Sin `atributos` la marca como fallida."""
        fila = IndiceVisualRepositorio.atributos_de(db, id_producto)
        if fila is None:
            fila = AtributosVisualesProductoORM(id_producto=id_producto)
            db.add(fila)
        valores = atributos or {}
        for atributo in ATRIBUTOS:
            setattr(fila, atributo, valores.get(atributo))
        fila.colores_secundarios = list(valores.get("colores_secundarios") or [])
        fila.imagen_url_indexada = imagen_url
        fila.origen = origen
        fila.estado = "indexado" if atributos is not None else "fallido"
        fila.motivo_fallo = None if atributos is not None else (motivo or "")[:200]
        fila.actualizado_en = func.now()
        db.flush()
        if confirmar:
            db.commit()
        return fila
