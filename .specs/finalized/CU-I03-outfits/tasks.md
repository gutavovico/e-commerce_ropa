# Tareas · CU-I03 — Armado de outfits («Completa el look»)   Estado: terminado

**Fase SDD:** 3 de 4. Spec y diseño aprobados (2026-12-18). Cada tarea se marca al terminarla, con sus
desviaciones. Aprobación por bloque: Backend → Web → Móvil.

## Bloque 1 · Backend

### Oleada 1 — Esquema
- [x] **T-01 · Migración `0025_outfits`** (`down_revision = "0024"`): `categorias.rol_outfit` nula con CHECK;
  `looks` y `look_prendas` con RLS, GRANT y FK compuestas. Verificación: `upgrade → downgrade → upgrade` en
  `pruebas-multitenant`; una sola cabeza.
  - Hecho (2026-12-18): `pruebas-multitenant` estaba en `0024`; ensayo correcto y una sola cabeza (`0025`).
- [x] **T-02 · ORM:** `rol_outfit` en `CategoriaORM`; `LookORM` y `LookPrendaORM`. Verificación: `test_esquema_bd`.
  - Hecho (2026-12-18): `test_esquema_bd` y `tests/modules/catalogo` 293/293.

### Oleada 2 — Motor puro
- [x] **T-03 · `motor.py`.** Verificación: plantillas por rol (superior↔inferior, completa sola, abrigo/accesorio
  como extra), herencia del rol del padre, un rol por look, un estampado, afinidad (compras, colección, color),
  orden y desempate, máximo 3 sin duplicados, curado primero (AC-1 a AC-4).
  - Hecho (2026-12-18): `test_cu_i03_motor.py` 25/25. **Desviación:** los looks se ordenan por la afinidad **media por
    par**, no por la suma del plan: con la suma, un conjunto de 3 prendas ganaba a un vestido comprado junto con la
    chaqueta solo por tener más pares. Un extra (abrigo, accesorio) se añade si suma afinidad con el look; a un vestido
    solo se le añade aunque no sume, porque sin extra no hay look.

### Oleada 3 — Servicios y routers
- [x] **T-04 · Repositorio y `OutfitsServicio.looks_de`**: candidatas con stock, compras conjuntas (SQL de solo
  lectura), atributos visuales, variantes disponibles y talla recomendada (CU-I02) para clientes. Verificación: tests
  AC-1 a AC-7 con sesión simulada.
  - Hecho (2026-12-18): `test_cu_i03_outfits.py` (looks con total y motivos, variantes con disponibilidad, talla
    recomendada solo para clientes, rol heredado, sin rol, sin stock, curado primero y curado con prenda sin stock, 404).
- [x] **T-05 · Administración:** roles de categoría y looks curados (validación O2, prendas de la empresa, nombre
  único), bitácora. Verificación: tests AC-8 a AC-10.
  - Hecho (2026-12-18): roles (rol efectivo, cambio, inválido, 404) y validación de looks (dos superiores, sin rol,
    de otra empresa, repetida, sin base, nombre repetido, válidos). El guardado real se ejercita en la integración (T-07).
- [x] **T-06 · Router** `/api/v1/outfits`. Verificación: tests HTTP de códigos y OpenAPI.

  - Hecho (2026-12-18): visitante, 403 en las 6 rutas de administración, 422 `LOOK_INVALIDO`. 41/41.
### Oleada 4 — Integración y cierre del bloque
- [x] **T-07 · `test_multitenant.py`:** compras conjuntas y looks de la empresa B no cruzan a FASHION STORE (AC-11).
  - Hecho (2026-12-18): 1/1 contra `pruebas-multitenant`; incluye el guardado real de un look curado (relación
    `prendas`) y la lectura con RLS desde FASHION STORE.
- [x] **T-08 · Prueba real en `pruebas-multitenant`:** asignar roles en FASHION STORE, crear un look curado y revisar
  los looks de varias prendas.
  - Hecho (2026-12-18): roles asignados en FASHION STORE (Camisas superior; Pantalones y Faldas inferior; Vestidos
    completa; Chaquetas abrigo; Accesorios accesorio) y look curado «Oficina elegante» (#3 blusa, #4 pantalón, #2
    blazer); quedan en la rama para la prueba manual. Resultados en 7 prendas: el curado sale primero con la vista
    delante; los generados llevan motivos reales; el vestido sale solo con abrigo; tallas recomendadas para la clienta
    cuando el asesor tiene datos. Sin accesorios porque la categoría está vacía.
- [x] **T-09 · Suite completa** `pytest -q`, integración y guardas en verde.
  - Hecho (2026-12-18): 1123/1123 (unitarias + integración + esquema, 13 min); guardas en verde.

## Bloque 2 · Web

- [x] **T-10 · Modelos y servicio** (looks, roles, looks curados). Verificación: spec con payloads literales.
  - Hecho (2026-12-18): `modules/catalogo/cu_i03_outfits/{modelos,servicios}`; spec 6/6 con payloads capturados de
    `pruebas-multitenant`. «Añadir el look» usa `CarritoService.agregarItem` en secuencia; como ese servicio relanza el
    `HttpErrorResponse` crudo, el mensaje sale del `detail` del backend.
- [x] **T-11 · «Completa el look» en el detalle** y panel «Añadir el look a la bolsa» (tallas preseleccionadas, éxito
  parcial). Verificación: spec + prueba manual.
  - Hecho (2026-12-18): `app-completa-el-look` antes del pie del detalle; spec 6/6 (curado primero, total sin «€»,
    enlaces, sin looks, visitante, talla del asesor preseleccionada, éxito parcial, quitar una prenda). Prueba manual
    pendiente (usuario).
- [x] **T-12 · Panel `/admin/outfits`** (`roleGuard` administrador; roles y looks curados; acceso desde el
  dashboard). Verificación: spec + `app.routes.spec.ts` + manual.
  - Hecho (2026-12-18): `OutfitsAdminComponent` (roles con «Heredar del padre» y rol efectivo, aviso sin roles, looks
    con selector de prendas que solo ofrece las que tienen rol; prendas de `/api/v1/admin/productos`, CU22); spec 6/6,
    prueba nueva en `app.routes.spec.ts` y acceso desde el dashboard. Prueba manual pendiente (usuario).
- [x] **T-13 · Cierre web:** `tsc`, `ng test --watch=false`, `ng build`, guardas.

  - Hecho (2026-12-18): `tsc` sin errores; `ng test` 789/789 (86 archivos); `ng build` completo; guardas en verde.
## Bloque 3 · Móvil

- [x] **T-14 · Datos y BLoC** (`ClienteHttpApi()`, DTO con `fromJson`, estados sellados). Verificación: tests con
  payloads literales.
  - Hecho (2026-12-18): `modulos/catalogo/cu_i03_outfits/{datos,presentacion}` (`OutfitsApiImpl` con
    `ClienteHttpApi()`, `OutfitsBloc` que reutiliza `CarritoApi.agregarItem` de CU11); `test/outfits_test.dart` con
    `test/mocks/mock_outfits.dart` (payload capturado de `pruebas-multitenant`).
- [x] **T-15 · Sección «Completa el look» en `PantallaProductoDetalle`** y hoja «Añadir el look a la bolsa».
  Verificación: tests de widget y teléfono físico.
  - Hecho (2026-12-18): `SeccionCompletaElLook` bajo los acordeones del detalle (tarjetas horizontales; pulsar otra
    prenda abre su detalle) y `HojaAnadirLook` (selector por prenda con la talla del asesor, «No añadir esta prenda»,
    resultado parcial). La pantalla de detalle gana `dispose` para liberar el BLoC. 9/9. Teléfono físico pendiente.
- [x] **T-16 · Cierre móvil:** `dart analyze --fatal-infos` y `flutter test`.

  - Hecho (2026-12-18): `dart analyze --fatal-infos` sin problemas; `flutter test` 395/395.
## Defectos encontrados durante la prueba manual (corregidos)

- **«Volver al Dashboard» llevaba al directorio de tiendas** (2026-12-18): los paneles enlazaban `/admin/dashboard`, ruta
  que no existe (el dashboard es `/admin`); el comodín `**` redirigía a `''`. Venía de CU21 y CU23–CU25 y se copió a los
  paneles de CU-I01, CU-I02 y CU-I03. Los 5 enlaces pasan a `/admin` y se añade la redirección
  `admin/dashboard → admin` (con prueba en `app.routes.spec.ts`). Va al CHANGELOG en T-19.

## Cierre del cambio

- [x] **T-17 · Guía de prueba** paso a paso (web y móvil) y usuarios con acceso.
  - Hecho (2026-12-18): guía paso a paso (web y móvil) y usuarios con acceso entregados en la conversación; el
    usuario aprobó el móvil tras probar.
- [x] **T-18 · Producción:** rama `respaldo-pre-0025` (usuario), `alembic upgrade head`, `alembic current` = `0025`,
  verificación de solo lectura; luego push y PR.
  - Hecho (2026-12-18): `respaldo-pre-0025` creada por el usuario; producción estaba en `0024`; `alembic upgrade head`
    → `0025`. Verificado con el rol de la app (solo lectura): 8 categorías sin rol y ningún look (se asignan tras
    desplegar).
- [x] **T-19 · Documentación:** `CHANGELOG.md`, spec permanente `.specs/modules/catalogo_productos/CU-I03-outfits.md`,
  `CLAUDE.md` (cadena hasta `0025`) y promoción a `.specs/finalized/`.
  - Hecho (2026-12-18): `CHANGELOG.md` (CU-I03 y enlace roto del dashboard), spec permanente, `CLAUDE.md` (cadena
    hasta `0025`, siguiente `0026`; outfits; dashboard en `/admin`) y promoción a `finalized/`.
