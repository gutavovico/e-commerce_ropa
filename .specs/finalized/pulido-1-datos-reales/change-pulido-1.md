# Cambio · Pulido 1 — Cero datos inventados, secretos por defecto y alcance de promociones   Estado: spec aprobada (2026-12-19)

## 1 · Spec

**Problema.** Tras los 6 CU de innovación, la revisión encontró textos y cifras que no salen de la base, dos secretos
con valor por defecto en el código y un formulario de promociones que no deja elegir la categoría ni el producto.

### Requisitos (aprobados por el usuario: P1 quitar, P2 sí, P3 promociones)

| ID | Dónde | Qué se arregla |
| :--- | :--- | :--- |
| D1 | Ficha de prenda (CU07, backend + web + móvil) | Se quita la valoración inventada («4,9 · 38 valoraciones»): no hay tabla de reseñas. |
| D2 | Ficha de prenda | Se quita «MODELO: 1,77M · TALLA 38 ES». |
| D3 | Ficha de prenda | El origen y la línea deducidos del nombre («ALTA COSTURA · MILÁN / LYON»…) se sustituyen por la categoría y la colección reales. |
| D4 | Ficha de prenda | La composición y los cuidados deducidos del nombre se quitan; se muestra la descripción real. |
| D5 | Ficha de prenda | La etiqueta inventada («EDICIÓN LIMITADA», «NOVEDAD»…) se sustituye por etiquetas con dato: «−N %» con promoción, «Agotada» sin stock. Si no hay ninguna, no se muestra etiqueta. |
| D6 | Ficha de prenda | Se quita «3 pagos sin intereses con Atelier Pay» (no existe ese medio de pago). |
| D7 | Ficha de prenda | Se quita «Beneficio Membresía Atelier» (no hay membresías). |
| D8 | Buscar (web, CU06) | Sin listas fijas de colecciones y colores: solo las del servidor; si fallan, el filtro se oculta con un aviso. |
| D9 | Asistente (móvil, CU19) | Sin respuestas inventadas sin conexión: «No pude conectar con el asistente» + reintentar. |
| S1 | `core/config.py` | `SMTP_PASSWORD` sin valor por defecto; sin variable, el correo funciona en modo simulador. |
| S2 | `core/config.py` | `TAREAS_TOKEN` sin valor por defecto; vacío, los endpoints de tareas responden 401. |
| P1 | Promociones (web, CU27) | Con alcance «Por categoría» aparece un selector con las categorías reales de la empresa; con «Por producto», un buscador de prendas. Al editar se preseleccionan; al volver a «Global» se limpian. |

### Ampliación (usuario, 2026-12-19: P4 «amplíalo a todo», P5 «frases genéricas»)
El barrido encontró la misma clase de datos inventados fuera de la ficha. Reglas únicas para todo el catálogo:
- **R-A · Subtítulo** de una prenda = nombre real de su colección; si no tiene, el de su categoría. Nunca deducido del
  nombre («SEDA DE LYON», «BIELLA 1850»…).
- **R-B · Etiqueta** solo con dato: «−N %» si hay promoción de catálogo, «ÚLTIMAS UNIDADES» con 1–5 unidades,
  «AGOTADA» sin stock; si no, ninguna. Nunca rotada por id ni por palabras del nombre.
- **R-C · Sin valoraciones** (no hay tabla de reseñas) ni medios de pago inexistentes («Atelier Pay», también en el
  checkout).
- **R-D · Boutiques, direcciones y horarios** solo de `sucursales` de la empresa; si no hay dato, el bloque no se
  muestra. Fuera «Calle Serrano 48», «Saint-Honoré», «Flagship Serrano (Madrid)» (también en Gemini y CU18).
- **R-E · Colecciones** solo del servidor: fuera la colección «canónica» y sus prendas (se mostraba mientras cargaba y
  al fallar, también en Menshopping); taller = proveedor real o nada; edición = temporada real.
- **R-F · Sin fotos de stock**: sin imagen, un recuadro neutro con el nombre; la portada de Inicio y el avatar del
  perfil no usan fotos de Unsplash.
- **R-G · Textos de marketing** que afirman hechos («tejidos de Biella y Lyon», «MADRID · PARÍS · BIELLA», blockchain,
  «stock sincronizado… Serrano») → frases genéricas válidas para cualquier empresa.

Inventario por zona: backend CU05, CU06, CU07, CU18, CU36, CU09 (ejemplo de esquema) y `gemini_service`; web landing,
Inicio, catálogo, Buscar, ficha, colecciones, perfil, bolsa, checkout y layout; móvil ficha, DTO, Inicio, catálogo,
Buscar, colecciones, perfil, checkout, bolsa y asistente.

### Criterios de aceptación
- **AC-1** Ninguna ficha de prenda (web ni móvil) muestra valoraciones, medidas de modelo, origen, composición,
  etiquetas, cuotas ni beneficios que no salgan de la base. Los DTO del móvil no rellenan valores ausentes con
  literales.
- **AC-2** Buscar no muestra opciones que el servidor no haya enviado.
- **AC-3** El asistente móvil sin conexión no responde como si fuera el asistente.
- **AC-4** El backend arranca sin `SMTP_PASSWORD` ni `TAREAS_TOKEN`; sin token, las tareas devuelven 401.
- **AC-5** Se puede crear y editar una promoción por categoría y por producto desde el formulario, y el backend la
  guarda con ese alcance.

### Fuera de alcance
- Añadir reseñas o datos de composición reales (requeriría tablas nuevas).
- Que las promociones rebajen el precio del catálogo: siguen siendo cupones (Q1).

### Pregunta resuelta
- **Q1** (usuario, 2026-12-19): no. Las promociones siguen funcionando como cupón; según el usuario el formulario exige
  siempre un código.

## 2 · Plan
- **Backend:**
  - `cu07_detalle_producto/servicio.py` y `esquemas.py`: quitar `rating_promedio`, `total_resenas`,
    `modelo_info`, `cuotas_info`, `beneficio_membresia`, `subtitulo_atelier`, `linea_confeccion` y la composición
    deducida.
  - `etiqueta_badge` pasa a salir de los datos (promoción o stock).
  - Las pruebas de CU07 se ajustan.
  - El contrato cambia: web y móvil se actualizan en el mismo PR.
- **Config:** `SMTP_PASSWORD: str = ""` y `TAREAS_TOKEN: str = ""`. El servicio de correo trata la contraseña
  vacía como modo simulador, y la comprobación del token rechaza un token vacío.
- **Web:**
  - Ficha de prenda: se quitan los bloques afectados.
  - `buscar-productos`: fuera los *fallback*.
  - Promociones: selectores condicionados al alcance, con datos de `/api/v1/admin/categorias` (CU23) y del
    listado de prendas de CU22.
- **Móvil:**
  - `producto_detalle_dto.dart` sin literales por defecto inventados.
  - `pantalla_producto_detalle.dart` sin la valoración ni la etiqueta inventadas.
  - `chatbot_api.dart` sin `_generarRespuestaFallbackLocal`.

**Plan de la ampliación:** un ayudante común en el backend (`catalogo/presentacion_real.py`: `linea_de(producto)` y
`etiqueta_de(porcentaje, stock)`) usado por CU05, CU06, CU07, CU18 y CU36; los campos inventados salen de los
esquemas (cambio de contrato: web y móvil en el mismo PR); un componente/estilo de «sin imagen» en web y móvil.

## 3 · Tareas
- [x] **T-01 · Backend CU07** sin datos inventados (D1–D7) + pruebas. *Hecho: servicio reescrito. Fuera además el SKU
  base fabricado, la foto de Unsplash sin imagen, la «galería de 4 ángulos» (recortes de la misma foto con rótulos
  inventados) y los valores de relleno de las variantes. `subtitulo_atelier` y `etiqueta_badge` se conservan con datos
  reales (ayudante `catalogo/presentacion_real.py`).*
- [x] **T-02 · Config** S1/S2 + pruebas (arranque sin variables, 401 sin token). *Hecho: `tests/test_config_secretos.py`;
  sin contraseña SMTP el correo no se envía y no se registra el código.*
- [x] **T-03 · Web ficha de prenda** (D1–D7) + specs. *Hecho: fuera también la «galería de 4 ángulos», el ajuste
  «1,75 m» y las métricas del vestidor, los beneficios de envío y devolución, el bloque de composición y cuidados, el
  «look Atelier» antiguo (CU-I03 lo sustituye) y el pie con boutiques en Madrid y París. Sin foto: recuadro neutro
  (`core/ui/imagen-prenda`).*
- [x] **T-04 · Web Buscar** (D8) + spec. *Hecho: también las pestañas de temporada y las tallas eran fijas; ahora todo
  sale de `filtros`.*
- [x] **T-05 · Web promociones** (P1): selectores de categoría y producto + spec. *Hecho: buscador de prendas contra el
  servidor (`/admin/productos` devuelve 50 por defecto). Desviación: la web leía `producto_nombre`/`categoria_nombre`,
  pero el backend envía `nombre_producto`/`nombre_categoria`; corregido.*
- [x] **T-06 · Móvil ficha y DTO** (D1–D7) + tests. *Hecho: fuera `skuBase`, `modeloInfo` y `composicion` del DTO;
  sin «4.9 · 38 reseñas VIP», galería de recortes, tabla de medidas fija (34–40), cortesías de champán ni
  «Flagship Serrano»; la descripción real va en su acordeón.*
- [x] **T-07 · Móvil asistente** (D9) + test. *Hecho: `ChatbotApiImpl` lanza `ChatbotException` sin servidor
  (`test/cu19_sin_servidor_test.dart`).*
- [x] **T-09 · Backend ampliación** (R-A…R-E): CU05, CU06, CU18, CU36, Gemini + pruebas. *Hecho: 1173 unitarias y guardas.
  Gemini ya no presenta a cualquier empresa como «Fashion Store, firma europea» ni inventa la boutique; su prompt
  prohíbe inventar sucursales y horarios. Colecciones: taller = proveedor real, edición = temporada real,
  disponibilidad por stock real.*
- [x] **T-10 · Web ampliación** (R-C…R-G): landing, Inicio, catálogo, Buscar, colecciones, perfil, bolsa, checkout,
  layout. *Hecho: 827 pruebas web, build y guardas. Fallos reales encontrados por el camino: colecciones leía
  `subtitulo_atelier` y `estado_disponibilidad` cuando el backend envía `subtitulo_textil` y `badge_disponibilidad`
  (siempre salía el texto de respaldo); la reserva se enviaba a la sucursal 1 si no se elegía ninguna. La landing usa
  `GET /api/v1/sucursales`; el perfil muestra iniciales en vez de la foto de una persona inventada.*
- [x] **T-11 · Móvil ampliación** (R-A…R-G). *Hecho: DTO de catálogo, Buscar, recomendaciones, colecciones y bolsa sin
  literales de relleno; Inicio, perfil, catálogo, colecciones, bolsa y pago sin boutiques, servicios, garantías,
  fotos de stock ni «búsquedas frecuentes» inventados; filtros de Buscar desde el servidor. 406 pruebas y
  `dart analyze --fatal-infos` limpio. Pendiente anotado: el QR del pago simulado apunta a un dominio ficticio
  (`fashionstore.atelier`), igual que en la web.*
- [x] **T-08 · Cierre:** suites, guardas, guía de prueba, `CHANGELOG.md`, push y PR.

## 4 · Checkpoint
| Fase | Estado |
| :--- | :--- |
| Spec | 🟢 Aprobada (2026-12-19), Q1 resuelta |
| Plan y tareas | 🟢 Aprobados (2026-12-19) |
| Implementación | 🟢 Terminado y probado por el usuario (2026-12-19) |
