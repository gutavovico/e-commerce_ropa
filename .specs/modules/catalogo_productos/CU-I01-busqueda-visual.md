# Especificación Técnica Permanente: Búsqueda visual por foto — CU-I01

**Fuente:** CU de innovación elegido por el usuario (2026-12-14); no figura en `SI2-Parcial1.md` ni en
`SI2-Parcial2.md`. Decisiones: P1 solo el plan más alto (Profesional) · P2 visitantes sí · P3 el catálogo
se indexa a mano desde el panel · Q1 `image_picker` · Q2 pesos de la tabla de abajo.
**Paquete de Dominio:** `catalogo`.
**Backend:** `app/modules/catalogo/cu_i01_busqueda_visual/` · modelo `AtributosVisualesProductoORM` en
`catalogo/modelos.py` · migración `0023_busqueda_visual` · `core/limite_frecuencia.py` ·
`GeminiService.extraer_atributos_visuales`.
**Frontend:** `src/app/modules/catalogo/cu_i01_busqueda_visual/` (`componentes/busqueda-visual`, dentro de
Buscar; `paginas/indice-visual-admin`, ruta `/admin/busqueda-visual`).
**Mobile:** `lib/src/modulos/catalogo/cu_i01_busqueda_visual/` (`PantallaBusquedaVisual`); icono de cámara
en `PantallaBuscarProductos`.
**Estado:** 🟢 Aprobado y verificado (2026-12-14), incluida la prueba manual en web y en teléfono.
**Historial del cambio:** `.specs/finalized/CU-I01-busqueda-visual/`.

---

## 1. Reglas

| ID | Regla |
| :--- | :--- |
| V1 | Comparación por **atributos visuales** con vocabulario cerrado, no por vectores. Gemini describe la foto con `responseSchema` (enums) y el servidor revalida: un valor fuera de lista es nulo. |
| V2 | Los atributos de cada prenda salen de su `imagen_url` y se guardan con la imagen de origen (`imagen_url_indexada`). Una prenda solo entra en la búsqueda si `estado = 'indexado'` y esa imagen sigue siendo la vigente: cambiarla la deja pendiente sin tocar CU22. |
| V3 | La foto del cliente no se guarda ni se registra (ni en logs). La bitácora anota `BUSQUEDA_VISUAL` con canal y número de resultados. |
| V4 | Sin `IA_API_KEY` no hay búsqueda (503 `BUSQUEDA_VISUAL_NO_DISPONIBLE`); nunca se inventan parecidos. |
| V5 | Funcionalidad de plan `busqueda_visual`, solo en **Profesional**. `requiere_funcionalidad` no valida sin usuario, así que el servicio llama a `SuscripcionServicio.validar` también para visitantes. |
| V6 | Solo prendas activas de la empresa del portal (`X-Tenant`, RLS). |
| V7 | Límite en memoria: 10 búsquedas/min por cliente (`usuario:<id>`) o IP (primera de `X-Forwarded-For`), y 60/min por empresa (no se esquiva falsificando la IP). Válido con **una** instancia del backend. |
| V8 | Indexación manual por el administrador, en lotes de 10, con las llamadas externas fuera de transacción. Una prenda fallida no se reintenta sola (`?incluir_fallidas=true`); si Gemini no responde, la prenda sigue pendiente y se corta el lote. Una corrección manual no se sobrescribe mientras la imagen no cambie. |
| V9 | Descarga de `imagen_url` con protección SSRF: solo `https`, solo IP públicas (también en cada redirección, máx. 3), 10 s, 5 MB, JPEG/PNG/WebP. Las rutas relativas (`/ar/...`) se completan con `URL_WEB_PUBLICA`. |

### Puntuación (`puntuacion.py`)

Suma de pesos de los atributos iguales: tipo 30 · color 25 · estampado 15 · largo 10 · silueta 8 · manga 5
· escote 4 · tejido 3. El color vale 12 si el dominante de un lado está entre los secundarios del otro. Si
el tipo es conocido en ambos lados y difiere, el máximo es 39. Mínimo para aparecer: **40**. Empate →
`id_producto` ascendente. Hasta 12 resultados.

## 2. Contratos (`/api/v1/busqueda-visual`)

| Método y ruta | Auth | Respuesta / errores |
| :--- | :--- | :--- |
| `GET /estado` | opcional + `X-Tenant` | `{disponible, motivo: "SIN_IA" \| "PLAN" \| null}` |
| `POST /` (multipart `foto`, `canal`: `web`\|`movil`) | opcional + `X-Tenant` | `{atributos_reconocidos, resultados: [{id_producto, nombre, precio (cadena), moneda, imagen_url, puntuacion, coincidencias, disponible, sucursales: [{id_sucursal, nombre, cantidad}]}]}` · 422 `IMAGEN_NO_VALIDA` / `PRENDA_NO_RECONOCIDA` · 403 plan · 429 `DEMASIADAS_BUSQUEDAS` · 502 `IA_NO_DISPONIBLE` · 503 `BUSQUEDA_VISUAL_NO_DISPONIBLE` |
| `GET /indice?estado=` | administrador | `[{id_producto, nombre, imagen_url, estado, origen, atributos, motivo_fallo}]` |
| `POST /indice?incluir_fallidas=` | administrador | `{indexadas, fallidas: [{id_producto, motivo}], pendientes_restantes}` |
| `PUT /indice/{id_producto}` | administrador | prenda con `origen: "manual"` · 422 valor fuera de vocabulario · 404 |

Lista vacía con atributos reconocidos (AC-4): web y móvil ofrecen buscar por texto con tipo, color y estampado.

## 3. Datos (`0023`)

`fashionstore.atributos_visuales_producto`: `id_tenant` (por defecto del contexto), `id_producto` (FK compuesta
a `productos`, `ON DELETE CASCADE`), los 8 atributos, `colores_secundarios VARCHAR(30)[]`,
`imagen_url_indexada`, `origen` (`ia`|`manual`), `estado` (`indexado`|`fallido`), `motivo_fallo`,
`actualizado_en`; `UNIQUE (id_tenant, id_producto)`, RLS `aislamiento_tenant`.

## 4. Verificación

Backend: `test_cu_i01_{puntuacion,descarga,gemini,busqueda_visual}.py`, `tests/core/test_limite_frecuencia.py`
e integración en `test_multitenant.py` (aislamiento y plan para visitantes). Web: specs del servicio, del
componente, del panel y de rutas. Móvil: `busqueda_visual_test.dart` y `pantalla_busqueda_visual_test.dart`,
con payloads literales capturados de `pruebas-multitenant`.

## 5. Pendiente conocido

- Ajustar los pesos con fotos externas reales (Q2 permite hacerlo sin cambiar el contrato).
- Las fotos del catálogo de prueba son genéricas y no corresponden a los nombres: para una demo hay que
  usar fotos correctas o corregir atributos a mano.
- Indexación automática (al guardar la prenda o con la tarea programada): propuesta, no aprobada.
