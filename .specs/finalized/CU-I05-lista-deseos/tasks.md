# Tareas · CU-I05 — Lista de deseos con alertas   Estado: aprobado (2026-12-18)

**Fase SDD:** 3 de 4. Spec y diseño aprobados (2026-12-18). Migración `0026`. Cada tarea se marca al terminarla, con sus
desviaciones. Aprobación por bloque: Backend → Web → Móvil.

## Bloque 1 · Backend

### Oleada 1 — Datos
- [x] **T-01 · Migración `0026_lista_deseos`** (tabla, RLS, GRANT, CHECK de `avisos_cliente`), `ListaDeseoORM` y
  `TIPOS_AVISO`. Verificación: `alembic -x db=pruebas upgrade → downgrade → upgrade`, `alembic heads` con una cabeza,
  `test_esquema_bd`.
  *Hecho: ensayada en pruebas (upgrade → downgrade → upgrade), una cabeza (`0026`), `test_esquema_bd` 5/5. El CHECK de
  `avisos_cliente` se reemplaza por nombre real (lo busca en `pg_constraint`) y queda como `chk_avisos_cliente_tipo`.*

### Oleada 2 — Motor puro
- [x] **T-02 · `motor.py`.** Verificación: transiciones de stock y de precio, alertas desactivadas, talla concreta o
  cualquiera. *Hecho: 6 pruebas.*

### Oleada 3 — Servicio y router
- [x] **T-03 · Repositorio y `ListaDeseosServicio`:** añadir, quitar, listar, ids, alertas por prenda y global, precio
  vigente con CU07, revisión por empresa con `AvisosServicio.crear`. Verificación: tests AC-1 a AC-7 y AC-9 con sesión
  simulada. *Hecho: la revisión bloquea las filas con `FOR UPDATE SKIP LOCKED` (dos revisiones a la vez no duplican) y
  confirma por empresa. Cambiar la talla reinicia el estado de stock a la talla nueva.*
- [x] **T-04 · Router** `/api/v1/lista-deseos` y llamada en `tareas-programadas.yml`. Verificación: tests HTTP (401, 403,
  422, 204, token de tareas) y OpenAPI. *Hecho: 17 pruebas de servicio y HTTP; paso nuevo en el workflow horario.*

### Oleada 4 — Integración y cierre del bloque
- [x] **T-05 · `test_multitenant.py`:** aislamiento (AC-8); revisión real que avisa al reponer stock y al aplicar una
  promoción, sin duplicar en la segunda pasada (AC-9). *Hecho. La promoción se inserta como CU27 (`tipo_descuento`,
  `valor_descuento` y `porcentaje_descuento`); el precio vigente sigue la regla de CU07, que lee `porcentaje_descuento` de
  las promociones enlazadas a la prenda.*
- [x] **T-06 · Prueba real en `pruebas-multitenant`** y captura de payloads literales para web y móvil. *Hecho: un
  cliente de FASHION STORE añade, lista y quita una prenda con promoción; la fila de prueba se borró al terminar.*
- [x] **T-07 · Suite completa**, integración y guardas en verde. *Hecho: 1127 unitarias, 63 de integración, guardas.*

## Bloque 2 · Web
- [x] **T-08 · `ListaDeseosService`** y modelos. Verificación: spec con payloads literales. *Hecho: 7 pruebas; los ids se
  recargan al cambiar de cliente o tienda; un empleado recibe un mensaje en vez de llamar a la API.*
- [x] **T-09 · Corazón persistente** en catálogo, búsqueda y detalle (visitante → login). Verificación: specs existentes
  y nuevas en verde. *Hecho, también en Inicio (cuarto corazón, no previsto). Desviación: el detalle mostraba «142
  GUARDADOS» fijo (backend `total_guardados=142` y web `|| 142`); ahora es el número real de listas que tienen la prenda
  (`ProductoDetalleRepositorio.contar_guardados`). El detalle guarda la talla elegida.*
- [x] **T-10 · Página «Mi lista de deseos»** y tarjeta del perfil con el número real. Verificación: spec + rutas.
  *Hecho: hoja `/{codigo}/lista-deseos` con `authGuard`; la tarjeta del perfil sustituye «12 Prendas guardadas».*
- [x] **T-11 · Cierre web:** `tsc`, `ng test`, `ng build`, guardas. *Hecho: 816 pruebas web; backend 1127.*

## Bloque 3 · Móvil
- [x] **T-12 · DTO, datasource y bloc** de la lista. Verificación: tests con payloads literales. *Hecho:
  `ListaDeseosBloc.instancia` compartido (ids por sesión y tienda), `ListaDeseosApiImpl` con `ClienteHttpApi()`.*
- [x] **T-13 · Corazón persistente y `PantallaListaDeseos`** desde Perfil. Verificación: tests de widget,
  `dart analyze --fatal-infos`, `flutter test`. *Hecho: corazón en Inicio, Catálogo, Buscar y detalle (con la talla
  elegida); la tarjeta del perfil móvil sustituye «12» inventado por el número real. 404 pruebas; el push de
  `deseo_*` abre la bandeja de avisos (ya existía).*

## Adenda R9 · Alerta de promoción (2026-12-19)
- [x] **T-16 · Backend:** `0026` con `promociones_avisadas` y tipo `deseo_promocion`, motor, repositorio y revisión.
  Verificación: pruebas del motor y del servicio, integración (una vez por promoción) y esquema. *Hecho: `0026`
  re-ensayada en pruebas (downgrade → upgrade ×2; borró las filas de prueba de la lista); 1130 unitarias, integración de
  CU-I05 y esquema en verde. Solo se avisan promociones con cupón: las que no lo tienen no se canjean en ningún pago.*
- [x] **T-17 · Web y móvil:** al pulsar una prenda de la lista se abre su detalle (fallo de la prueba del usuario).
  Verificación: specs y tests de widget. *Hecho: web, toda la tarjeta (los avisos y «Quitar» no navegan), 817 pruebas;
  móvil, `InkWell` que recarga la lista al volver, 405 pruebas; APK de pruebas regenerado.*

## Cierre del cambio
- [x] **T-14 · Guía de prueba** paso a paso y usuarios con acceso; APK de pruebas.
- [x] **T-15 · Producción y documentación:** rama `respaldo-pre-0026` (la crea el usuario), `0026` en producción,
  `CHANGELOG.md`, spec permanente, `CLAUDE.md`, promoción a `finalized`, push y PR.

*T-14/T-15 hechas (2026-12-19): el usuario probó web y móvil; `0026` aplicada en producción tras `respaldo-pre-0026` (`alembic current` = 0026).*
