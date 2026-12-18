# Tareas · CU-I04 — Reposición inteligente y transferencias entre sucursales   Estado: completado (2026-12-18)

**Fase SDD:** 3 de 4. Spec y diseño aprobados (2026-12-18). Sin migración. Cada tarea se marca al terminarla, con sus
desviaciones. Aprobación por bloque: Backend → Web (sin móvil).

## Bloque 1 · Backend

### Oleada 1 — CU24 (cambios compatibles)
- [x] **T-01 · Transferencia de CU24:** `id_temporada` opcional en `TransferenciaInterSucursalIn` (sin él, la fila de
  origen con más stock y la de destino de esa temporada: corrige `MultipleResultsFound`, D2) y parámetro
  `respetar_minimo` (por defecto `False`) que, tras el bloqueo, responde 409 si el origen quedaría bajo su mínimo (D1).
  Verificación: pruebas nuevas de ambos casos y las de CU24 existentes en verde.
  *Hecho: 27 pruebas de CU24 en verde (5 nuevas). Desviación: además, `confirmar=False` deja el `commit` al llamador,
  para que la bitácora de CU-I04 y la transferencia se confirmen juntas; error nuevo 409 `ORIGEN_BAJO_MINIMO`.*

### Oleada 2 — Motor puro
- [x] **T-02 · `motor.py`.** Verificación: cobertura y «sin movimiento», umbral del mínimo y del objetivo, cantidad
  sugerida, exceso, emparejamiento déficit–exceso sin repartir dos veces el mismo stock, desempate, el origen nunca
  queda bajo su mínimo, orden por urgencia. *Hecho: 8 pruebas en verde. El motivo legible se arma en el servicio (necesita los nombres).*

### Oleada 3 — Servicio y router
- [x] **T-03 · Repositorio y `ReposicionServicio`:** inventario y ventas agregadas por fila, predicción del modelo de ML
  activo (D4), filtrado del encargado (D3), aprobación con `respetar_minimo` y bitácora, CSV. Verificación: tests AC-1 a
  AC-7 y AC-9 con sesión simulada.
  *Hecho: el motor corre con todas las sucursales y luego se filtra lo visible (un excedente ajeno cubre al
  encargado). Un encargado que pide una sucursal ajena con `id_sucursal` recibe 403. La bitácora y la transferencia se
  confirman en un solo `commit`.*
- [x] **T-04 · Router** `/api/v1/reposicion`. Verificación: tests HTTP (403 cajero y cliente, 422 parámetros, CSV) y
  OpenAPI. *Hecho: 24 pruebas de servicio y HTTP en verde; CSV con BOM para Excel.*

### Oleada 4 — Integración y cierre del bloque
- [x] **T-05 · `test_multitenant.py`:** dos aprobaciones simultáneas no dejan el origen bajo su mínimo (concurrencia
  real); dos temporadas ya no dan 500; los datos de la empresa B no aparecen en FASHION STORE (AC-8).
  *Hecho: 2 pruebas en verde. Con 5 unidades y mínimo 2, dos aprobaciones de 2 a la vez: una deja 3 y la otra recibe
  409 `ORIGEN_BAJO_MINIMO`. La prueba de aislamiento ejercita también el endpoint de CU24 sin temporada.*
- [x] **T-06 · Prueba real en `pruebas-multitenant`:** registrar stock en una segunda sucursal con CU24 y alguna venta,
  revisar sugerencias y aprobar una transferencia.
  *Hecho: con los datos de FASHION STORE en pruebas el resultado es vacío y correcto (todo el stock en una sucursal, ninguna
  fila bajo su mínimo: AC-9). El flujo sugerir → aprobar → kardex → bitácora se ejercitó contra Neon en T-05; la prueba
  manual con stock en una segunda sucursal queda en la guía (T-11).*
- [x] **T-07 · Suite completa** `pytest -q`, integración y guardas en verde.
  *Hecho: 1100 unitarias, 62 de integración y guardas en verde.*

## Bloque 2 · Web

- [x] **T-08 · Modelos y servicio.** Verificación: spec con payloads literales. *Hecho: payload serializado por el backend real.*
- [x] **T-09 · Página `/admin/reposicion`** (`roleGuard` administrador y encargado; acceso desde el dashboard): controles,
  tablas, «Aprobar» con confirmación, CSV, estados vacíos. Verificación: spec + `app.routes.spec.ts` + manual.
  *Hecho: confirmación en línea (sin `window.confirm`); tras un 409 recalcula sin borrar el motivo. El filtro por sucursal
  no se puso en la página (el encargado ya ve solo lo suyo); la API lo admite.*
- [x] **T-10 · Cierre web:** `tsc`, `ng test --watch=false`, `ng build`, guardas. *Hecho: 800 pruebas en verde.*

## Cierre del cambio

- [x] **T-11 · Guía de prueba** paso a paso y usuarios con acceso.
  *Fallo hallado en la prueba manual (2026-12-18): tras aprobar, la misma transferencia seguía sugerida. La fila creada a
  mano en destino era de la temporada 1 y el stock llegó a la del origen (5); el motor medía cada temporada por separado.
  Corregido: el riesgo se mide por (sucursal, prenda) sumando temporadas, con el mayor mínimo; la transferencia sale de la
  fila de origen con más stock y no cede más de lo que esa fila tiene sobre su propio mínimo (`cedible`). 3 pruebas nuevas.
  También: CSV con «;» (Excel en español) y campo `puede_aprobar` en cada transferencia, para que el encargado del
  destino la vea sin el botón «Aprobar» (la aprueba quien entrega, R7).*
- [x] **T-12 · Producción:** sin migración; push y PR tras las pruebas. *Hecho: rama `gustavo-cu-i04`.*
- [x] **T-13 · Documentación:** `CHANGELOG.md` (CU-I04 y el defecto de temporadas de CU24), spec permanente
  `.specs/modules/gestion_operativa/CU-I04-reposicion.md`, `CLAUDE.md` y promoción a `.specs/finalized/`.
  *Hecho. Añadido a petición del usuario: «Cerrar sesión» en «Mi perfil» del empleado (`/admin/perfil`).*
