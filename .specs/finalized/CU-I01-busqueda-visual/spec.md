# Requisitos · CU-I01 — Búsqueda visual por foto   Nivel: 3   Estado: aprobado (2026-12-14)

**ID del cambio:** `CU-I01-busqueda-visual`
**Fase SDD:** 1 de 4 (Requisitos). Diseño en `plan.md`, tareas en `tasks.md`, puertas en `checkpoint.md`.
**Fuente:** CU de innovación elegido por el usuario (2026-12-14). No figura en `SI2-Parcial1.md` ni en
`SI2-Parcial2.md`: el flujo se define aquí y no se infiere del nombre.
**Paquete:** `catalogo` (`cu_i01_busqueda_visual`).
**Actores:** Cliente (web y móvil), visitante del portal de una tienda. Administrador (prepara el índice).
**Nivel 3 porque** añade una migración (`0023`, tabla nueva de empresa con RLS), envía imágenes a una
integración externa (Gemini) y entra en el plan de suscripción.

---

## Problema

El cliente ve una prenda en la calle o en redes y no sabe describirla con palabras («vestido midi
cruzado con manga globo»), así que la búsqueda por texto (CU06) no le sirve. Esa intención de compra se
pierde.

## Decisiones propuestas (se aprueban con la spec)

| ID | Decisión | Por qué |
| :--- | :--- | :--- |
| V1 | **Comparación por atributos visuales, no por vectores.** Gemini (ya integrado, `GeminiService`, `IA_API_KEY`) describe la foto con un vocabulario cerrado: tipo de prenda, color dominante, colores secundarios, estampado, largo, escote, manga, silueta y tejido aparente. Cada prenda del catálogo tiene esos mismos atributos guardados. La búsqueda puntúa las coincidencias en el servidor. | Sin dependencias nuevas ni la extensión `pgvector`; el resultado es **explicable** («coincide en color, estampado floral y largo midi»), y se puede probar con datos deterministas. |
| V2 | **Los atributos de cada prenda se extraen de su `imagen_url`** con la misma llamada a Gemini, una vez, y se guardan en una tabla nueva `atributos_visuales_producto` (por empresa, con RLS). Se recalculan cuando cambia la imagen. El administrador puede indexar el catálogo de su empresa y corregir a mano los atributos de una prenda. | Indexar en cada búsqueda sería lento y caro. La corrección manual evita depender a ciegas de la IA. |
| V3 | **La foto del cliente no se guarda**, ni en la base, ni en el disco, ni en los registros: se procesa en memoria y se descarta. Solo queda en la bitácora que hubo una búsqueda (sin la imagen). | Privacidad: puede ser una foto de otra persona. |
| V4 | **Sin clave de Gemini no hay búsqueda visual:** el endpoint responde 503 `BUSQUEDA_VISUAL_NO_DISPONIBLE` y la interfaz oculta la opción. No hay simulador que devuelva prendas «parecidas» al azar. | Regla «Cero datos inventados»: un falso parecido es un dato inventado. |
| V5 | **Funcionalidad de plan `busqueda_visual`** (P2-CU12), validada con `requiere_funcionalidad`. Qué planes la incluyen se decide al sembrarla en `funcionalidades` (pregunta abierta P1). | Cada llamada a Gemini cuesta; la plataforma lo cobra por plan. |
| V6 | **Solo prendas de la empresa del portal**, activas y con imagen indexada. El resultado lleva el stock por sucursal que ya da CU09. | Multitenancy y la regla de no mezclar catálogos (FASHION STORE femenino, Menshopping masculino). |

---

## Comportamiento (EARS)

### Búsqueda del cliente
- **AC-1** Cuando el cliente envía una foto (JPEG, PNG o WebP, hasta 5 MB) desde el portal de una tienda,
  el sistema deberá devolver hasta 12 prendas de esa empresa ordenadas por parecido, cada una con su
  puntuación (0–100), los atributos que coinciden, precio, imagen y disponibilidad por sucursal.
- **AC-2** El sistema deberá devolver también los atributos que reconoció en la foto, para que el
  cliente vea qué entendió («vestido · rojo · floral · midi»).
- **AC-3** Si la foto no contiene una prenda reconocible, entonces el sistema deberá responder 422
  `PRENDA_NO_RECONOCIDA` con un mensaje que sugiera otra foto, sin devolver resultados.
- **AC-4** Si ninguna prenda alcanza la puntuación mínima (40), entonces el sistema deberá responder 200
  con la lista vacía y los atributos reconocidos, y la interfaz deberá ofrecer la búsqueda por texto con
  esos atributos ya escritos.
- **AC-5** Si el archivo no es una imagen admitida o supera 5 MB, entonces el sistema deberá responder 422
  sin llamar a Gemini.
- **AC-6** Si Gemini falla o tarda más de 15 s, entonces el sistema deberá responder 502
  `IA_NO_DISPONIBLE`. Si no hay clave configurada, 503 `BUSQUEDA_VISUAL_NO_DISPONIBLE` (V4).
- **AC-7** Si la empresa no tiene la funcionalidad `busqueda_visual` en su plan, entonces el sistema
  deberá responder 403 con el código que ya usa P2-CU12, y la interfaz no deberá mostrar la opción.
- **AC-8** El sistema deberá devolver solo prendas activas de la empresa del contexto (`X-Tenant`), nunca
  de otra (verificado contra la RLS en `test_multitenant.py`).
- **AC-9** El sistema no deberá guardar la foto en ningún lugar (V3). La bitácora deberá registrar la
  búsqueda con el canal y el número de resultados.
- **AC-10** Un mismo cliente o dirección IP no podrá hacer más de 10 búsquedas visuales por minuto; la
  siguiente recibe 429.

### Índice del catálogo (administrador)
- **AC-11** Cuando el administrador pide indexar el catálogo, el sistema deberá extraer los atributos de
  las prendas activas de su empresa que tengan imagen y no estén indexadas (o cuya imagen cambió), y
  devolver cuántas indexó, cuántas fallaron y por qué.
- **AC-12** Cuando se crea una prenda o cambia su `imagen_url` (CU22), sus atributos deberán marcarse como
  pendientes de indexar; la prenda no aparece en la búsqueda visual hasta indexarse.
- **AC-13** El administrador deberá poder ver y corregir los atributos de una prenda; una corrección
  manual no la sobrescribe una reindexación automática.
- **AC-14** Encargado, cajero y cliente no podrán indexar ni corregir atributos (403).

### Clientes
- **Web:** en Buscar (raíz), un botón de cámara para subir o arrastrar una foto; los resultados se
  muestran en la misma pantalla. En el panel, una sección para indexar y corregir atributos.
- **Móvil:** en Buscar, un botón para tomar o elegir una foto (`image_picker`); los resultados llevan al
  detalle de la prenda (hoja con `BackButton`).

## Fuera de alcance
- Buscar por parecido entre prendas del catálogo («más como esta») sin foto del cliente.
- Recortar o elegir una prenda concreta dentro de una foto con varias prendas: se toma la más visible.
- Vectores de imagen o `pgvector` (V1). Puede ser una mejora posterior sin cambiar el contrato.
- Guardar el historial de búsquedas visuales del cliente.

## Preguntas resueltas (usuario, 2026-12-14)
- **P1** `busqueda_visual` solo en el **plan más alto**. En los planes sembrados (`0012`) es
  **Profesional**; la migración `0023` la asigna solo a él. El super administrador puede añadirla a otro
  plan desde P2-CU06 si crea uno superior.
- **P2** Un visitante sin sesión **sí** puede usarla, con el límite por IP de AC-10. (Corrección al
  diseñar: el asistente CU19 **no** tiene límite por minuto; el límite se construye nuevo en este cambio.)
- **P3** El catálogo actual (FASHION STORE y Menshopping) **sí** se indexa, con el endpoint de AC-11,
  lanzado a mano por el administrador de cada empresa.

## Riesgos
- **Calidad de Gemini:** puede reconocer mal un atributo. Mitigación: vocabulario cerrado, corrección
  manual (AC-13) y puntuación ponderada (tipo y color pesan más que el escote).
- **Costo:** una llamada por búsqueda. Mitigación: plan (V5) y límite por minuto (AC-10).
- **Imágenes externas:** las `imagen_url` actuales son de Unsplash. Si una no descarga, la prenda queda
  sin indexar y se informa en AC-11; no bloquea las demás.
