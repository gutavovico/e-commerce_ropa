# Especificación Técnica Permanente: Reposición inteligente y transferencias entre sucursales — CU-I04

**Fuente:** CU de innovación elegido por el usuario; no figura en los documentos de los parciales.
Decisiones: P1 demanda por ventas reales, la predicción de ML solo como referencia · P2 ventana 30 días y cobertura
objetivo 14 (ajustables 7–90 y 7–60) · P3 solo web · P4 todos los planes.
**Paquete de Dominio:** `gestion_operativa`.
**Backend:** `app/modules/gestion_operativa/cu_i04_reposicion/` (`motor.py` puro, `repositorio.py`, `servicio.py`,
`router.py`, `esquemas.py`). Sin migración ni tablas nuevas. Cambios compatibles en CU24 (`transferir_mercaderia`).
**Frontend:** `src/app/modules/gestion_operativa/cu_i04_reposicion/` (página `/admin/reposicion`, enlace bajo «Consultar
inventario global» en el dashboard).
**Mobile:** no aplica (P3).
**Estado:** 🟢 Aprobado y verificado (2026-12-18), incluida la prueba manual en web.
**Historial del cambio:** `.specs/finalized/CU-I04-reposicion/`.

---

## 1. Reglas

| ID | Regla |
| :--- | :--- |
| R1 | Demanda = unidades de ventas `pagada` por (sucursal, variante) en la ventana. La última predicción del modelo de ML **activo** para esa prenda y sucursal se muestra como referencia; sin modelo, nada. |
| R2 | Se agregan las temporadas de una prenda en una sucursal: disponible = suma; mínimo = el mayor. Cobertura = disponible ÷ ventas diarias; sin ventas, «sin movimiento» (`null`). |
| R3 | Riesgo si `disponible <= mínimo` o `cobertura < objetivo`. Sugerido = `max(mínimo + 1, ⌈diarias × objetivo⌉) − disponible` (mínimo 1). Informativo, se exporta a CSV (`;`, con BOM). Orden: sin movimiento primero, luego cobertura ascendente. |
| R4 | Exceso si `cobertura > 2 × objetivo` o (sin movimiento y disponible > mínimo). Excedente = `disponible − max(mínimo, ⌈diarias × objetivo⌉)`, acotado a lo que la fila de origen con más stock tiene sobre su propio mínimo. Cada déficit toma el mayor excedente de la misma variante (desempate por id); un excedente no se promete dos veces. |
| R5 | Aprobar llama a CU24 con `respetar_minimo=True` (comprobado tras el `FOR UPDATE`) y `confirmar=False`; la bitácora (`TRANSFERENCIA_SUGERIDA_APROBADA`) y el kardex se confirman en el mismo `commit`. Motivo «Reposición sugerida (CU-I04)». |
| R6 | Nada se guarda de las sugerencias: se calculan al pedirlas. |
| R7 | El motor corre con todas las sucursales de la empresa; el encargado ve las filas de sus sucursales y las transferencias cuyo origen **o** destino es suyo, pero solo aprueba las de origen suyo (`puede_aprobar`). Cajero y cliente: 403. |
| R8 | Todos los planes. |

## 2. Contratos (`/api/v1/reposicion`)

| Método y ruta | Auth | Salida / errores |
| :--- | :--- | :--- |
| `GET ?ventana=30&objetivo=14&id_sucursal=` | administrador, encargado | `{ventana, objetivo, reposicion: [{id_sucursal, sucursal, id_variante, sku, producto, talla, color, id_temporada, disponible, stock_minimo, vendidas, ventas_diarias, cobertura_dias \| null, sugerido, prediccion_ml \| null}], transferencias: [{id_sucursal_origen, origen, id_sucursal_destino, destino, id_variante, sku, producto, talla, color, id_temporada, cantidad, motivo, puede_aprobar}]}` · 422 fuera de rango · 403 sucursal ajena |
| `POST /transferencias` | administrador, encargado | `{id_sucursal_origen, id_sucursal_destino, id_variante, id_temporada, cantidad}` → comprobante de CU24 · 409 `STOCK_INSUFICIENTE` / `ORIGEN_BAJO_MINIMO` · 403 origen no autorizado |
| `GET /csv` | administrador, encargado | `text/csv` con la reposición sugerida |

**CU24 (`POST /api/v1/admin/inventario/transferencia`):** `id_temporada` opcional; sin ella, sale de la fila de origen
con más stock y entra en la de destino de esa temporada (antes, dos temporadas daban `MultipleResultsFound`).

## 3. Verificación

Backend: `test_cu_i04_motor.py` (9), `test_cu_i04_reposicion.py` (27), 5 nuevas en `test_cu24_inventario_stock.py` e
integración en `test_multitenant.py` (sugerir → aprobar → kardex y bitácora; dos temporadas en CU24; aislamiento; dos
aprobaciones simultáneas contra Neon: una pasa y la otra recibe 409 `ORIGEN_BAJO_MINIMO`). Web: servicio y página con
payloads literales.

## 4. Pendiente conocido

- La página no ofrece filtro por sucursal (la API sí); el encargado ya ve solo lo suyo.
- La reposición al proveedor no crea pedidos: no existe módulo de compras.
