"""Servicio de integración con IA para FashionStore (Google Gemini Flash + Fallback Determinista).

Provee explicabilidad estilística y motivos de recomendación para CU18.
Si `IA_API_KEY` está configurada, utiliza la API de Google Gemini Flash (vía HTTP REST).
Si la clave está ausente o la API externa no responde en el tiempo límite (timeout 3s),
conmuta de forma automática y transparente a una síntesis determinista de alta costura
sin costo y sin interrupción del servicio.
"""

import base64
import json
import logging
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Sequence

from core.config import settings

logger = logging.getLogger("fashionstore.gemini_service")


class IANoDisponibleError(Exception):
    """Ningún modelo de Gemini respondió a tiempo o con un formato válido."""


class GeminiService:
    """Cliente ligero y desacoplado para servicios de IA y explicabilidad."""

    GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent"
    GEMINI_FALLBACK_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite-preview:generateContent"

    def __init__(self, api_key: Optional[str] = None):
        # `None` toma la clave de la configuración; una cadena vacía fuerza el fallback determinista
        # (con `or`, `api_key=""` caía en la clave real del `.env` y llamaba a Gemini). Mismo
        # criterio que `StripeService`.
        self.api_key = api_key if api_key is not None else settings.IA_API_KEY

    def generar_motivo_recomendacion(
        self,
        categoria_principal: str,
        coleccion_principal: Optional[str] = None,
        sucursal_nombre: Optional[str] = "Flagship Serrano (Madrid)",
        nombre_prenda_reciente: Optional[str] = None,
    ) -> str:
        """Genera un motivo editorial para la sección 'Recomendado para ti'.

        Ejemplo esperado:
        'Basado en tu última adquisición de sastrería y seda en Flagship Serrano (Madrid).'
        """
        if self.api_key:
            try:
                motivo_ia = self._consultar_gemini(
                    categoria_principal=categoria_principal,
                    coleccion_principal=coleccion_principal,
                    sucursal_nombre=sucursal_nombre,
                    nombre_prenda_reciente=nombre_prenda_reciente,
                )
                if motivo_ia:
                    return motivo_ia
            except Exception as e:
                logger.warning(
                    "Fallo al consultar Google Gemini Flash (%s). Conmutando a fallback determinista.",
                    str(e),
                )

        return self.generar_motivo_fallback(
            categoria_principal=categoria_principal,
            coleccion_principal=coleccion_principal,
            sucursal_nombre=sucursal_nombre,
        )

    def generar_respuesta_chat(
        self,
        mensaje_usuario: str,
        contexto_prendas: list,
        contexto_sucursales: list,
    ) -> Optional[str]:
        """Genera una respuesta en lenguaje natural para el asistente de estilo."""
        if not self.api_key:
            return None

        url = f"{self.GEMINI_API_URL}?key={self.api_key}"

        resumen_prendas = "\n".join(
            f"- {p.get('nombre')} (Categoría: {p.get('categoria')}, Precio: Bs. {p.get('precio')})"
            for p in contexto_prendas
        ) or "Prendas selectas de alta costura y sastrería."

        resumen_sucursales = "\n".join(
            f"- {getattr(s, 'nombre', str(s))}: {getattr(s, 'direccion', '')} (Horario: {getattr(s, 'horario_apertura', '09:00')} a {getattr(s, 'horario_cierre', '20:00')})"
            for s in contexto_sucursales
        ) or "Boutiques Atelier Serrano y Equipetrol."

        prompt = (
            "Eres el Asistente de Estilo y Atención al Cliente de 'Fashion Store', una firma europea de alta costura.\n"
            "Responde en español con un tono cortés, refinado, conciso (máximo 2 párrafos breves, menos de 80 palabras).\n"
            "REGLA ESTRICTA: No inventes precios ni prendas fuera de la información provista a continuación.\n\n"
            f"[PRENDAS REALES DEL CATÁLOGO]:\n{resumen_prendas}\n\n"
            f"[SUCURSALES Y HORARIOS REALES]:\n{resumen_sucursales}\n\n"
            f"[CONSULTA DEL CLIENTE]:\n{mensaje_usuario}\n\n"
            "Respuesta:"
        )

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "maxOutputTokens": 500,
                "thinkingConfig": {"thinkingBudget": 0},
            },
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=6.0) as response:
                if response.status == 200:
                    body = json.loads(response.read().decode("utf-8"))
                    candidates = body.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts and "text" in parts[0]:
                            texto = parts[0]["text"].strip()
                            if texto:
                                return texto.strip('"')
        except Exception as e:
            logger.warning("Fallo al consultar Gemini para asistente chatbot (%s).", str(e))

        return None

    def _consultar_gemini(
        self,
        categoria_principal: str,
        coleccion_principal: Optional[str],
        sucursal_nombre: Optional[str],
        nombre_prenda_reciente: Optional[str],
    ) -> Optional[str]:
        """Envía solicitud a Google Gemini Flash con timeout estricto."""
        url = f"{self.GEMINI_API_URL}?key={self.api_key}"

        prompt = (
            "Eres el director de estilo de 'FASHION STORE', una firma europea de alta costura, "
            "sastrería artesanal y tejidos nobles. "
            "Genera UNA SOLA frase breve y sofisticada (máximo 16 palabras) para el encabezado 'Recomendado para ti'. "
            f"El cliente adquirió recientemente prendas de categoría '{categoria_principal}' "
            f"{f'en la colección {coleccion_principal}' if coleccion_principal else ''} "
            f"en la boutique '{sucursal_nombre or 'Flagship Serrano (Madrid)'}'. "
            "Empieza con 'Basado en tu última adquisición de...' o 'Inspirado en tu selección de...'. "
            "Responde únicamente con la frase, sin comillas ni texto adicional."
        )

        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 100,
                "thinkingConfig": {"thinkingBudget": 0},
            },
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=5.0) as response:
            if response.status == 200:
                body = json.loads(response.read().decode("utf-8"))
                candidates = body.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        texto = parts[0]["text"].strip()
                        if texto:
                            return texto.strip('"').strip("'")

        return None

    # --- CU-I01 · Búsqueda visual por foto ---------------------------------------------------------

    PRESUPUESTO_VISION_SEGUNDOS = 15.0  # AC-6: entre el modelo principal y el de respaldo

    def extraer_atributos_visuales(
        self,
        imagen: bytes,
        mime: str,
        vocabulario: Dict[str, Sequence[str]],
        max_colores_secundarios: int = 3,
    ) -> Optional[Dict[str, Any]]:
        """Describe la prenda más visible de la imagen con el vocabulario cerrado.

        Devuelve el JSON del modelo (`es_prenda` y un valor por atributo, sin revalidar: lo hace el
        servicio), `None` si no hay clave, o lanza `IANoDisponibleError` si ningún modelo respondió a
        tiempo. La imagen nunca se escribe en los logs (CU-I01 V3).
        """
        if not self.api_key:
            return None

        propiedades: Dict[str, Any] = {"es_prenda": {"type": "BOOLEAN"}}
        for atributo, valores in vocabulario.items():
            propiedades[atributo] = {"type": "STRING", "enum": list(valores), "nullable": True}
        propiedades["colores_secundarios"] = {
            "type": "ARRAY",
            "items": {"type": "STRING", "enum": list(vocabulario["color_dominante"])},
        }

        instrucciones = (
            "Analiza la prenda de vestir más visible de la imagen. Si no hay ninguna prenda de vestir, "
            "responde es_prenda=false y deja el resto nulo. Si la hay, responde es_prenda=true y describe "
            "solo esa prenda con los valores permitidos; usa null cuando un atributo no se vea con claridad. "
            f"colores_secundarios: hasta {max_colores_secundarios} colores distintos del dominante."
        )
        payload = {
            "contents": [{
                "parts": [
                    {"inline_data": {"mime_type": mime, "data": base64.b64encode(imagen).decode("ascii")}},
                    {"text": instrucciones},
                ]
            }],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 400,
                "responseMimeType": "application/json",
                "responseSchema": {"type": "OBJECT", "properties": propiedades, "required": ["es_prenda"]},
                "thinkingConfig": {"thinkingBudget": 0},
            },
        }
        cuerpo = json.dumps(payload).encode("utf-8")

        inicio = time.monotonic()
        for url in (self.GEMINI_API_URL, self.GEMINI_FALLBACK_API_URL):
            restante = self.PRESUPUESTO_VISION_SEGUNDOS - (time.monotonic() - inicio)
            if restante <= 1:
                break
            try:
                texto = self._post_json(url, cuerpo, timeout=restante)
                resultado = json.loads(texto)
                if isinstance(resultado, dict) and isinstance(resultado.get("es_prenda"), bool):
                    return resultado
                logger.warning("Gemini devolvió atributos visuales con formato inesperado.")
            except Exception as exc:  # noqa: BLE001 - se prueba el modelo de respaldo
                logger.warning(
                    "Fallo de Gemini al extraer atributos visuales (%s %s) con %s.",
                    type(exc).__name__, getattr(exc, "code", ""), url.rsplit("/", 1)[-1].split(":")[0],
                )

        raise IANoDisponibleError("El servicio de IA no respondió a tiempo.")

    def _post_json(self, url: str, cuerpo: bytes, timeout: float) -> str:
        """POST a `generateContent` con la clave en cabecera; devuelve el texto de la primera parte."""
        req = urllib.request.Request(
            url,
            data=cuerpo,
            headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
        partes = (body.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        if not partes or "text" not in partes[0]:
            raise ValueError("respuesta sin texto")
        return partes[0]["text"]

    @staticmethod
    def generar_motivo_fallback(
        categoria_principal: str,
        coleccion_principal: Optional[str] = None,
        sucursal_nombre: Optional[str] = None,
    ) -> str:
        """Generador determinista con copy editorial de alta costura a costo cero."""
        boutique = sucursal_nombre or "Flagship Serrano (Madrid)"
        cat_lower = categoria_principal.lower().strip()

        if "vestid" in cat_lower or "seda" in cat_lower:
            return f"Basado en tu última adquisición de sastrería y seda en {boutique}."
        elif "blazer" in cat_lower or "chaqueta" in cat_lower or "traje" in cat_lower:
            return f"Basado en tu última selección de sastrería y lana virgen en {boutique}."
        elif "abrigo" in cat_lower:
            return f"Inspirado en tu última adquisición de prendas de abrigo y paño noble en {boutique}."
        elif "pantalon" in cat_lower or "falda" in cat_lower:
            return f"Basado en tu preferencia por siluetas depuradas y corte artesanal en {boutique}."
        else:
            if coleccion_principal:
                return f"Basado en tu afinidad por la colección {coleccion_principal} en {boutique}."
            return f"Basado en tu última adquisición de {cat_lower} en {boutique}."


# Instancia singleton accesible para el módulo
gemini_service = GeminiService()
