# Tareas · CU-I01 — Búsqueda visual por foto   Estado: terminado

**Fase SDD:** 3 de 4. Spec y diseño aprobados (2026-12-14). Cada tarea se marca al terminarla, con sus
desviaciones. Aprobación por bloque: Backend → Web → Móvil.

## Bloque 1 · Backend

### Oleada 1 — Esquema
- [x] **T-01 · Migración `0023_busqueda_visual`** (`down_revision = "0022"`): tabla, RLS, GRANT,
  funcionalidad y plan Profesional (`plan.md`). Verificación: `upgrade → downgrade → upgrade` en
  `pruebas-multitenant`; `alembic heads` con una sola cabeza.
  - Hecho (2026-12-14): `pruebas-multitenant` estaba en `0022`; ensayo `upgrade → downgrade → upgrade`
    correcto y una sola cabeza (`0023`). **Desviación:** RLS habilitada pero no `FORCE`, igual que `0021`:
    la app no es dueña de las tablas, así que `ENABLE` basta (el plan decía «forzada»).
- [x] **T-02 · ORM** `AtributosVisualesProductoORM` en `catalogo/modelos.py` y `busqueda_visual` en
  `FUNCIONALIDADES`. Verificación: `test_esquema_bd` en verde contra `pruebas-multitenant`.
  - Hecho (2026-12-14): `test_esquema_bd` 5/5 contra `DATABASE_URL_PRUEBAS`. (Se sospechó que el panel
    del super administrador tenía la lista de funcionalidades escrita a mano; al revisarlo en el bloque
    Web resultó ser solo el nombre de una pestaña: las funcionalidades se cargan del backend.)

### Oleada 2 — Piezas puras
- [x] **T-03 · `vocabulario.py` y `puntuacion.py`.** Verificación: tabla de casos (coincidencia total =
  100, tipo distinto ≤ 39, color en secundarios = 12, nulos neutros, desempate por `id_producto`).
  - Hecho (2026-12-14): `tests/modules/catalogo/test_cu_i01_puntuacion.py` 9/9. Precisión: el tope de 39
    solo aplica si el tipo es conocido en ambos lados (con un tipo nulo la prenda puntúa normal).
- [x] **T-04 · `core/limite_frecuencia.py`** (ventana deslizante, reloj inyectable). Verificación: 10
  permitidas y la 11.ª rechazada dentro del minuto; se libera al pasar el minuto; claves independientes.
  - Hecho (2026-12-14): `tests/core/test_limite_frecuencia.py` 5/5. Además: un rechazo no consume cupo y
    las claves viejas se purgan para no crecer sin fin. Usa `time.monotonic` (mide intervalos, no fechas).
- [x] **T-05 · `descarga.py`** (SSRF). Verificación: rechaza `http`, IP privada / loopback / link-local,
  redirección a otro host, > 5 MB y `Content-Type` no imagen; acepta una `https` pública (simulada).
  - Hecho (2026-12-14): `test_cu_i01_descarga.py` 17/17. **Precisión:** se siguen hasta 3 redirecciones,
    pero cada destino se revalida (https y solo IP públicas), en vez de prohibir cambiar de host: los CDN
    de imágenes suelen redirigir. Riesgo residual de rebinding de DNS anotado en el módulo.
- [x] **T-06 · `GeminiService.extraer_atributos_visuales`.** Verificación: con respuesta HTTP simulada,
  valores fuera de vocabulario pasan a nulo; sin clave devuelve `None`; timeout → error de IA; la imagen
  no aparece en los logs.
  - Hecho (2026-12-14): `test_cu_i01_gemini.py` 6/6; CU18 y CU19 siguen en verde. Decisiones: el
    vocabulario entra como parámetro (`integrations/` no importa módulos); presupuesto de 15 s repartido
    entre principal y respaldo; error nuevo `IANoDisponibleError`; la clave va en la cabecera
    `x-goog-api-key` y no en la URL (no sale en trazas). Los métodos existentes no se tocaron.

### Oleada 3 — Servicios y router
- [x] **T-07 · `BusquedaVisualServicio.buscar` y `estado`**, en el orden de comprobaciones del plan.
  Verificación: tests AC-1 a AC-7 y AC-9 con Gemini y sesión simulados.
  - Hecho (2026-12-14), en `test_cu_i01_busqueda_visual.py`. Desviaciones:
    - **Errores nuevos en `core/errors.py`** (`BadGatewayError` → 502, `TooManyRequestsError` → 429) con
      su manejador en `main.py`: no existían.
    - **Límite por empresa** (60/min) además del de cliente/IP (10/min): la IP sale de la primera entrada
      de `X-Forwarded-For` (Render arranca sin `--proxy-headers` y la web llega por Vercel), que el
      cliente puede falsificar; el límite por empresa no se puede esquivar y acota el costo de Gemini.
    - **Stock propio en vez de CU09:** CU09 calcula por variante (sin `id_variante` toma solo la primera);
      `stock_por_sucursal` suma todas las variantes activas de la prenda por sucursal activa.
    - El tipo de imagen se decide por la **firma del archivo**, no por el `Content-Type` del cliente.
    - Un `tipo_prenda` nulo en la foto cuenta como prenda no reconocida (AC-3): sin tipo no hay búsqueda útil.
- [x] **T-08 · `IndiceVisualServicio`** (indexar en lotes de 10, listar, corregir). Verificación: tests
  AC-11 a AC-13, incluida la prenda cuya `imagen_url` cambió (AC-12) y la manual que no se sobrescribe.
  - Hecho (2026-12-14). Decisiones: descarga y Gemini se hacen **sin transacción abierta** y cada prenda
    se confirma en la suya; si Gemini no responde, la prenda sigue pendiente y se corta el lote. Una
    prenda **fallida** (URL rota, sin prenda) no se reintenta sola, porque el bucle de la web no
    terminaría nunca: se reintenta con `POST /indice?incluir_fallidas=true` (parámetro nuevo).
- [x] **T-09 · Router** `/api/v1/busqueda-visual` registrado en `catalogo/router.py`. Verificación: tests
  HTTP de códigos (403 por rol en AC-14, 429 en AC-10, 422 de archivo en AC-5) y OpenAPI generado.
  - Hecho (2026-12-14): `test_cu_i01_busqueda_visual.py` 42/42 (servicio + HTTP); OpenAPI con las 5 rutas.

### Oleada 4 — Integración y cierre del bloque
- [x] **T-10 · `test_multitenant.py`:** aislamiento entre empresas (AC-8) y plan Básico rechazado también
  para visitantes (D1). Verificación: en verde contra `pruebas-multitenant`.
  - Hecho (2026-12-14): 2/2 contra `pruebas-multitenant`. Cubren además, con la base real, las consultas
    del repositorio (puntuación 80, stock por sucursal) y AC-12 (cambiar la imagen saca la prenda).
- [ ] **T-11 · Prueba real en `pruebas-multitenant`:** indexar FASHION STORE y Menshopping con Gemini real
  y buscar con 3–5 fotos reales. Anotar aciertos y fallos para ajustar pesos (Q2).
  - Parcial (2026-12-14). **Hecho:** FASHION STORE indexada con Gemini real (20 de 21; #14 «la imagen no
    muestra una prenda reconocible»). 4 búsquedas reales de extremo a extremo con fotos del propio catálogo:
    cada una devuelve su prenda primera (97–100) y parecidos razonables debajo (52–62).
  - **Pendiente:** fotos **externas** (del usuario) para medir el parecido de verdad y ajustar pesos; y
    Menshopping, que está en plan **Básico** en esta rama: con P1 no tiene la funcionalidad (decisión del
    usuario).
  - **Hallazgos:**
    - Las fotos del catálogo de prueba son genéricas de Unsplash y **no corresponden a los nombres**; varias
      se repiten entre prendas distintas (#12 «Pantalón sastre» y #17 «Blusa camisera» comparten la foto de
      un vestido morado). La IA describe bien la foto; para la demo, el catálogo necesita fotos correctas o
      corrección manual (AC-13).
    - Imágenes relativas (`/ar/...`, Menshopping y #22): se completan con `URL_WEB_PUBLICA` (variable nueva
      en `core/config.py`, por defecto la web de producción). #22 se indexó así.
    - El modelo principal `gemini-3-flash-preview` responde **429** (cuota de la clave); el de respaldo cubre
      cada búsqueda. El log ahora incluye el código HTTP y el modelo.
- [x] **T-12 · Suite completa** `pytest -q` y `bash .github/scripts/guardas.sh` en verde.
  - Hecho (2026-12-14): unitarias 926/926; integración + esquema 63/63 contra `pruebas-multitenant`
    (11 min); guardas en verde.

## Bloque 2 · Web

- [x] **T-13 · Modelos y servicio** (`estado`, `buscar` con `FormData`, `indice`). Importes como `string`.
  Verificación: spec con payloads literales copiados del backend.
  - Hecho (2026-12-14): `modules/catalogo/cu_i01_busqueda_visual/{modelos,servicios}`; spec 9/9. Payloads
    capturados de `pruebas-multitenant` con Gemini real en `busqueda-visual.fixtures.ts`. Incluye el
    vocabulario para los desplegables y la presentación legible de los valores («sin_manga» → «sin manga»).
- [x] **T-14 · Botón y resultados en Buscar** (chips de atributos, tarjetas, `rutaPortal`, estado vacío
  que rellena la búsqueda por texto; oculto si `disponible = false`). Verificación: spec del componente
  y prueba manual con `ng serve`.
  - Hecho (2026-12-14): componente propio `app-busqueda-visual` bajo la barra de Buscar (la página solo gana
    una línea y `buscarPorTextoSugerido`); spec 8/8 y una prueba nueva en `buscar-productos`. Valida tipo y
    tamaño en el cliente antes de enviar; vista previa con `URL.createObjectURL`, liberada al cerrar o
    destruir. **Desviaciones:** sin tokens `space-*` (no existen en el proyecto; se usa la escala de
    Tailwind como el resto de pantallas). Prueba manual en navegador: **OK** (usuario, 2026-12-14), tras levantar
    el backend contra `pruebas-multitenant` (arrancado sin `DATABASE_URL` iba a producción y el botón se ocultaba).
- [x] **T-15 · Panel `/admin/busqueda-visual`** con `roleGuard` (administrador): tabla por estado,
  indexación con progreso, edición con desplegables. Verificación: spec + `app.routes.spec.ts` + manual.
  - Hecho (2026-12-14): `IndiceVisualAdminComponent`, spec 6/6, prueba nueva en `app.routes.spec.ts` y acceso
    desde el dashboard del administrador. La indexación encadena lotes **mientras bajen los pendientes**
    (si no bajan —IA caída o fallidas que vuelven a fallar— se detiene); botón «Reintentar las con error»
    con `incluir_fallidas`. Prueba manual en navegador: **OK** (usuario, 2026-12-14).
- [x] **T-16 · Cierre web:** `tsc`, `ng test --watch=false`, `ng build`.
  - Hecho (2026-12-14): `tsc` sin errores; `ng test` 742/742 (79 archivos); `ng build` completo; guardas en verde.

## Bloque 3 · Móvil

- [x] **T-17 · `image_picker`** en `pubspec.yaml` y permisos de cámara y galería (Android e iOS).
  - Hecho (2026-12-14): `image_picker ^1.2.4` (`flutter pub add`); iOS: `NSPhotoLibraryUsageDescription`
    nuevo y `NSCameraUsageDescription` ampliado. Android no necesita entradas nuevas, pero el manifiesto ya
    declara `CAMERA` (vestidor): si el permiso no está concedido, abrir la cámara falla; la pantalla lo
    captura y ofrece la galería (verificar en teléfono, T-19). `pubspec.lock` ya venía modificado antes.
- [x] **T-18 · Datos y BLoC** (`ClienteHttpApi()`, multipart, DTO con `fromJson`, estados sellados).
  Verificación: tests con payloads literales del backend.
  - Hecho (2026-12-14): `modulos/catalogo/cu_i01_busqueda_visual/{datos,dominio,presentacion/bloc}`;
    `test/busqueda_visual_test.dart` 12/12 con `test/mocks/mock_busqueda_visual.dart` (payloads capturados de
    `pruebas-multitenant`). Sin respuestas inventadas si no hay servidor (a diferencia del módulo CU19):
    `estado` sin red oculta la opción y `buscar` muestra el error.
- [x] **T-19 · Botón en Buscar y pantalla de resultados** (hoja con `BackButton`, precio en `Wrap`).
  Verificación: test de widget y prueba en teléfono físico.
  - Hecho (2026-12-14): icono de cámara en la barra de Buscar (solo si `estado.disponible`); hoja de origen
    cámara / galería; `image_picker` reduce a ≤1600 px y calidad 85; `PantallaBusquedaVisual` (hoja con
    `BackButton`) con chips, tarjetas que abren `PantallaProductoDetalle`, error y AC-4 (devuelve el texto con
    `Navigator.pop` y Buscar lo ejecuta). Tokens de `AppTheme`. `test/pantalla_busqueda_visual_test.dart` 5/5.
    Prueba en teléfono físico: **OK** (usuario, 2026-12-14), con un APK de release apuntando al backend local.
- [x] **T-20 · Cierre móvil:** `dart analyze --fatal-infos` y `flutter test`.
  - Hecho (2026-12-14): `dart analyze --fatal-infos` sin problemas; `flutter test` 365/365.

## Cierre del cambio

- [x] **T-21 · Producción:** rama de respaldo `respaldo-pre-0023` en Neon, `alembic upgrade head` en
  producción, `alembic current` = `0023`, y solo entonces push / PR.
  - Hecho (2026-12-14): rama `respaldo-pre-0023` creada por el usuario en la consola de Neon; producción
    estaba en `0022`; `alembic upgrade head` → `0023`. Verificado con el rol de la app (solo lectura):
    FASHION STORE `disponible=True` (21 prendas, 0 indexadas: se indexan desde el panel tras desplegar) y
    Menshopping `PLAN`. Después, push de la rama `gustavo` y PR a `main`.
- [x] **T-22 · Documentación:** `CHANGELOG.md` si hubo defectos, spec permanente
  `.specs/modules/catalogo_productos/CU-I01-busqueda-visual.md`, `CLAUDE.md` (cadena hasta `0023`,
  límite de frecuencia en memoria, `IndiceVisualServicio`) y promoción a `.specs/finalized/`.
  - Hecho (2026-12-14): entrada en `CHANGELOG.md`, spec permanente
    `.specs/modules/catalogo_productos/CU-I01-busqueda-visual.md`, `CLAUDE.md` (cadena hasta `0023`, siguiente
    `0024`; límite de frecuencia; búsqueda visual; numeración CU-I) y promoción a `.specs/finalized/`.
