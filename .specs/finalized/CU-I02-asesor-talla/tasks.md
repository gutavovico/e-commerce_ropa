# Tareas · CU-I02 — Asesor de talla inteligente   Estado: terminado

**Fase SDD:** 3 de 4. Spec y diseño aprobados (2026-12-14). Cada tarea se marca al terminarla, con sus
desviaciones. Aprobación por bloque: Backend → Web → Móvil.

## Bloque 1 · Backend

### Oleada 1 — Esquema
- [x] **T-01 · Migración `0024_asesor_talla`** (`down_revision = "0023"`): medidas en `clientes`, tabla
  `guia_tallas` con RLS y GRANT. Verificación: existe `uq_categorias_tenant_pk`; `upgrade → downgrade →
  upgrade` en `pruebas-multitenant`; una sola cabeza.
  - Hecho (2026-12-14): `uq_categorias_tenant_pk` existe; `pruebas-multitenant` estaba en `0023`; ensayo
    correcto y una sola cabeza (`0024`). Además del plan: los rangos de la guía se limitan a 50–200 cm en la
    base (CHECK), igual que las medidas del cliente.
- [x] **T-02 · ORM:** columnas nuevas en `ClienteORM` y `GuiaTallaORM` en `catalogo/modelos.py`.
  Verificación: `test_esquema_bd` en verde contra `pruebas-multitenant`.
  - Hecho (2026-12-14): `test_esquema_bd` y `tests/modules/autenticacion_seguridad` 118/118.

### Oleada 2 — Motor puro
- [x] **T-03 · `motor.py`.** Verificación: tabla de casos por fuente y prioridad, empates (la mayor en medidas,
  la más reciente en historial), sistemas distintos (AC-4), `Única` (AC-8), calce con el umbral exacto
  (2 de 3 no basta, 2 de 3 con 3 sí, 3 de 4 sí) y ajuste en el extremo (AC-2).
  - Hecho (2026-12-14): `test_cu_i02_motor.py` 26/26. Precisiones: «2 cambios» no llegan al mínimo de 3; 2 de 4
    no son dos tercios; los cambios entre sistemas (M → 38) no cuentan para el calce; el ajuste por calce no
    altera la confianza de la fuente.

### Oleada 3 — Servicios y routers
- [x] **T-04 · Repositorio** (SQL de solo lectura para ventas y cambios; ORM para guías y prendas) y
  **`AsesorTallaServicio.recomendar`**. Verificación: tests AC-1 a AC-5, AC-7 y AC-8 con sesión simulada.
  - Hecho (2026-12-14): `test_cu_i02_asesor_talla.py` (recomendación: medidas, historial, calce, sin datos,
    visitante, talla única, guía de la categoría padre, 404). Un empleado con sesión se trata como visitante.
- [x] **T-05 · Medidas en el perfil (CU04):** campos en esquemas y servicio, `DELETE /perfil/medidas`,
  bitácora sin valores. Verificación: tests AC-6 y AC-12; los tests de CU04 existentes siguen en verde.
  - Hecho (2026-12-14): `test_cu_i02_medidas_perfil.py` 11/11 (rangos, guardar, borrar, bitácora sin valores,
    403 para otros roles); los tests de CU04 existentes siguen en verde. Sin medidas en la petición no se registra evento.
- [x] **T-06 · Guías y calce (administrador):** guardar con validación de solapes, borrar, listar, informe de
  calce. Verificación: tests AC-9 a AC-11.
  - Hecho (2026-12-14): guardar (solapes, talla repetida o inexistente, filas inválidas, categoría inexistente),
    borrar, listar e informe de calce, en `test_cu_i02_asesor_talla.py`.
- [x] **T-07 · Router** `/api/v1/asesor-talla` registrado. Verificación: tests HTTP de códigos y OpenAPI.

  - Hecho (2026-12-14): visitante, cliente, empleado como visitante, 403 por rol en las 4 rutas de administración;
    OpenAPI con `/asesor-talla/*` y `DELETE /perfil/medidas`. Backend del CU: 158/158 con autenticación.
### Oleada 4 — Integración y cierre del bloque
- [x] **T-08 · `test_multitenant.py`:** ventas, cambios y guía de la empresa B no influyen en FASHION STORE;
  las medidas del cliente valen en ambas (AC-13).
  - Hecho (2026-12-14): 1/1 contra `pruebas-multitenant`. Con RLS real: en B la recomendación sale de la talla
    recibida en el cambio (la devuelta no cuenta) y luego de las medidas + guía; desde FASHION STORE no se ven
    la guía, la venta ni el cambio de B; las medidas del cliente sí.
- [x] **T-09 · Prueba real en `pruebas-multitenant`:** guía de una categoría de FASHION STORE, un cliente con
  medidas y otro con historial, y comprobar las recomendaciones.
  - Hecho (2026-12-14): guía de **Vestidos** (36/38/40) creada con el servicio y medidas 90/70/96 para
    `madame.perfil@fashionstore.com` (quedan en la rama para la prueba manual). Resultados coherentes en las 21
    prendas: Vestidos → 38 (alta, por medidas); historial → media; preferida → baja; prendas de una sola talla sin
    recomendación. AC-4 con datos reales: `joaco@gmail.com` compró 38 y M en Pantalones y recibe 38 en la prenda
    con tallas numéricas y M en la de letras.
- [x] **T-10 · Suite completa** `pytest -q`, integración y guardas en verde.
  - Hecho (2026-12-14): 1056/1056 (unitarias + integración + esquema contra `pruebas-multitenant`, 12 min);
    guardas en verde.

## Bloque 2 · Web

- [x] **T-11 · Modelos y servicio** (asesor, guías, calce, medidas del perfil). Verificación: spec con payloads
  literales del backend.
  - Hecho (2026-12-14): `modules/catalogo/cu_i02_asesor_talla/{modelos,servicios}`; spec 5/5 con payloads de
    `pruebas-multitenant` (`asesor-talla.fixtures.ts`; el de calce sigue la forma de `CalcePrendaOut` porque la rama no
    tenía cambios). Categorías y tallas del editor salen de `/api/v1/admin/{categorias,tallas}` (CU23).
- [x] **T-12 · Asesor en el detalle de prenda** (recomendación, motivos, seleccionar talla, enlace al perfil) y
  **guía de tallas** en el enlace que hoy está muerto. Verificación: spec + prueba manual.
  - Hecho (2026-12-14): `app-asesor-talla` bajo el selector de talla del detalle; spec 6/6 y una prueba nueva en el
    detalle. Los **dos** enlaces muertos («Guía de medidas…» junto a las tallas y «Guía de tallas…» del pie) abren la
    guía y solo se muestran si la categoría la tiene (salida `hayGuia`). Prueba manual pendiente (usuario).
- [x] **T-13 · «Mis medidas» en el perfil del cliente** (formulario tipado, borrar). Verificación: spec + manual.
  - Hecho (2026-12-14): `app-mis-medidas` en la columna de preferencias del perfil (formulario tipado, 120–220 / 50–200,
    enteros; guardar con `PerfilService.actualizarPerfil`, borrar con `borrarMedidas()` nuevo); spec 6/6.
    **Defecto corregido:** el perfil rellenaba `talla_preferida` con «38» cuando no había, y al guardar cualquier cambio
    ese 38 se grababa como dato inventado (y el asesor lo usaría). Ahora queda vacío, con opción «Sin talla
    preferida»; 2 pruebas nuevas en `perfil.component.spec.ts`. Entrada en `CHANGELOG.md` en T-22.
- [x] **T-14 · Panel `/admin/asesor-talla`** (`roleGuard` administrador; editor de guía e informe de calce;
  acceso desde el dashboard). Verificación: spec + `app.routes.spec.ts` + manual.
  - Hecho (2026-12-14): `AsesorTallaAdminComponent` (lista de categorías con o sin guía, editor tallas × medidas con
    las tallas marcadas, borrar, informe de calce); spec 6/6, prueba nueva en `app.routes.spec.ts` y acceso desde el
    dashboard. Prueba manual pendiente (usuario).
- [x] **T-15 · Cierre web:** `tsc`, `ng test --watch=false`, `ng build`, guardas.

  - Hecho (2026-12-14): `tsc` sin errores; `ng test` 769/769 (83 archivos); `ng build` completo; guardas en verde.
## Bloque 3 · Móvil

- [x] **T-16 · Datos y BLoC** (`ClienteHttpApi()`, DTO con `fromJson`, estados sellados). Verificación: tests con
  payloads literales.
  - Hecho (2026-12-14): `modulos/catalogo/cu_i02_asesor_talla/{datos,dominio,presentacion/bloc}` (`AsesorTallaBloc` y
    `MedidasBloc`); `test/asesor_talla_test.dart` 10/10 con `test/mocks/mock_asesor_talla.dart`. Las medidas se leen y
    guardan por el perfil (CU04). **Defecto corregido también en el móvil:** el editor del perfil proponía «38» sin
    talla preferida y lo guardaba; ahora queda vacío («Sin talla preferida»). **Hallazgo no corregido:** la pantalla
    de perfil pinta un perfil de demostración inventado («Ana Valenzuela», «Nivel Platino») mientras carga o si
    falla; se plantea al usuario aparte.
- [x] **T-17 · Tarjeta del asesor y guía de tallas en `PantallaProductoDetalle`.** Verificación: test de widget y
  teléfono físico.
  - Hecho (2026-12-14): widget `TarjetaAsesorTalla` bajo el selector de tallas (pulsar la talla llama a
    `ProductoDetalleBloc.seleccionarTalla`; guía en hoja inferior; se oculta si falla o con talla única).
    `test/asesor_talla_widgets_test.dart`. Teléfono físico pendiente (usuario).
- [x] **T-18 · «Mis medidas» en el perfil.** Verificación: test de widget y teléfono físico.
  - Hecho (2026-12-14): **desviación** — en vez de una sección dentro del perfil, una opción «Mis medidas» en
    «Preferencias y Configuración» que abre la hoja `PantallaMisMedidas` (con `BackButton`): la pantalla de perfil ya
    tiene más de 1000 líneas y las hojas son la norma de navegación. Teléfono físico pendiente (usuario).
- [x] **T-19 · Cierre móvil:** `dart analyze --fatal-infos` y `flutter test`.

  - Hecho (2026-12-14): `dart analyze --fatal-infos` sin problemas; `flutter test` 381/381 (16 nuevas).
## Defectos encontrados durante la prueba manual (fuera del alcance del CU, corregidos)

- **Botón «Configurar servidor» del login móvil sin respuesta** (2026-12-18): el `Positioned` del botón iba antes del
  contenido en el `Stack` de `pantalla_login.dart`; el contenido ocupa toda la pantalla y le robaba los toques.
  Movido al final del `Stack`. Prueba nueva en `test/pantalla_login_test.dart` (falla sin el arreglo). Va al CHANGELOG en T-22.
- **Recordatorio de entorno:** «No route to host» en el teléfono venía de que el PC cambió de IP (Wi-Fi `192.168.0.7` →
  cable `192.168.0.17`); el APK de pruebas lleva la IP fija. Se recompiló con la nueva.

## Cierre del cambio

- [x] **T-20 · Guía de prueba** paso a paso (web y móvil) y usuarios con acceso, para el usuario.
  - Hecho (2026-12-14): guía paso a paso (web y móvil) y usuarios con acceso entregados al usuario en la conversación.
- [x] **T-21 · Producción:** rama `respaldo-pre-0024` (usuario), `alembic upgrade head`, `alembic current` =
  `0024`, verificación de solo lectura; luego push y PR.
  - Hecho (2026-12-18): `respaldo-pre-0024` creada por el usuario; producción estaba en `0023`; `alembic upgrade head`
    → `0024`. Verificado con el rol de la app (solo lectura): la consulta del login carga usuario y cliente con las
    columnas nuevas, el asesor recomienda para una clienta real y no hay guías todavía.
- [x] **T-22 · Documentación:** `CHANGELOG.md`, spec permanente
  `.specs/modules/catalogo_productos/CU-I02-asesor-talla.md`, `CLAUDE.md` (cadena hasta `0024`; ubicación real de
  `VentaORM`) y promoción a `.specs/finalized/`.
  - Hecho (2026-12-18): `CHANGELOG.md` (CU y dos defectos), spec permanente, `CLAUDE.md` (cadena hasta `0024`,
    siguiente `0025`; `VentaORM` en `comercial/cu28_ventas_reservas`; `levantar_pruebas.ps1`) y promoción a `finalized/`.
