# Diseño · CU-I04 — Reposición inteligente y transferencias entre sucursales   Nivel: 3   Estado: aprobado (2026-12-18)

**Fase SDD:** 2 de 4. Requisitos aprobados en `spec.md` (2026-12-18). Sin migración.

---

## Hallazgos que condicionan el diseño

| ID | Hallazgo | Consecuencia |
| :--- | :--- | :--- |
| D1 | `ServicioGestionInventario.transferir_mercaderia` (CU24) bloquea con `FOR UPDATE`, valida el acceso del encargado al **origen**, escribe el kardex y **hace `commit` propio**. No comprueba el mínimo del origen. | El control de R4/R5 («el origen no queda bajo su mínimo») tiene que ir **dentro** de la transferencia, tras el bloqueo: se añade un parámetro opcional `respetar_minimo` (por defecto `False`, así CU24 se comporta igual). Comprobarlo antes, fuera del bloqueo, permitiría que dos aprobaciones a la vez lo rompieran. |
| D2 | **Defecto latente en CU24:** la transferencia busca el inventario solo por `(sucursal, variante)` con `scalar()`. La clave única real incluye `id_temporada` (`CLAUDE.md`): con dos temporadas da `MultipleResultsFound` (500). | Se corrige en el mismo cambio: `TransferenciaInterSucursalIn` admite `id_temporada` opcional; si viene, filtra por ella; si no, toma la fila de origen con más stock y la de destino de esa misma temporada. Entrada en `CHANGELOG.md`. |
| D3 | `SucursalesEmpleadoServicio.autoriza(usuario, id_sucursal)` (P2-CU03) es la forma de comprobar las sucursales del encargado. | El filtrado de la vista (R7) usa ese servicio; la autorización de la transferencia ya la hace CU24 sobre el origen. |
| D4 | `predicciones_ml` guarda la demanda esperada por prenda y sucursal (`demanda_esperada`, `periodo`) de un modelo (`modelos_ml.activo`). | Referencia opcional (R1): última predicción del modelo activo para esa prenda y sucursal; si no hay modelo activo, `null`. |

## Backend

### Paquete `gestion_operativa/cu_i04_reposicion/`

`motor.py` (puro), `repositorio.py`, `servicio.py`, `router.py`, `esquemas.py`.

**Motor (`motor.py`), por fila de inventario `(sucursal, variante, temporada)`:**

- `ventas_diarias = unidades vendidas en la ventana / días de la ventana` (Decimal; ventas `pagada` de esa variante en esa
  sucursal).
- `cobertura_dias = disponible / ventas_diarias`, o `None` («sin movimiento») si no hubo ventas (R2).
- **Riesgo / reposición (R3):** `disponible <= stock_minimo` o `cobertura < objetivo`. Cantidad sugerida =
  `max(stock_minimo + 1, ceil(ventas_diarias × objetivo)) − disponible`, mínimo 1. Urgencia: cobertura ascendente
  (`None` con disponible bajo mínimo va primero).
- **Exceso (R4):** `cobertura > 2 × objetivo` o (`sin movimiento` y `disponible > stock_minimo`). Excedente =
  `disponible − max(stock_minimo, ceil(ventas_diarias × objetivo))`.
- **Transferencias (R4):** para cada variante con déficit en una sucursal, se busca la sucursal con mayor excedente de esa
  misma variante (desempate por id). Cantidad = `min(excedente, necesidad)`. Cada excedente se reparte una vez (no se
  promete el mismo stock a dos destinos). Motivo legible con los números reales.

### Contratos (`/api/v1/reposicion`)

| Método y ruta | Auth | Entrada | Salida / errores |
| :--- | :--- | :--- | :--- |
| `GET /` | administrador, encargado | `?ventana=30` (7–90) `&objetivo=14` (7–60) `&id_sucursal=` opcional | `{ventana, objetivo, reposicion: [{id_sucursal, sucursal, id_variante, sku, producto, talla, color, id_temporada, disponible, stock_minimo, vendidas, ventas_diarias, cobertura_dias \| null, sugerido, prediccion_ml \| null}], transferencias: [{id_sucursal_origen, origen, id_sucursal_destino, destino, id_variante, sku, producto, talla, color, id_temporada, cantidad, motivo}]}` · 422 parámetros fuera de rango |
| `POST /transferencias` | administrador, encargado | `{id_sucursal_origen, id_sucursal_destino, id_variante, id_temporada, cantidad}` | comprobante de CU24 · 409 stock insuficiente o bajo el mínimo · 403 origen no autorizado |
| `GET /csv` | administrador, encargado | mismos parámetros que `GET /` | `text/csv` con la reposición sugerida (R3, AC-7) |

- **Encargado (R7):** las filas de `reposicion` y las transferencias se limitan a las que tocan sus sucursales autorizadas
  (en las transferencias, origen **o** destino suyo, para que vea qué le llegará); solo puede aprobar si el origen es suyo
  (lo hace cumplir CU24).
- **Aprobar (AC-4/AC-5):** el servicio llama a `transferir_mercaderia(..., respetar_minimo=True)` con el motivo
  «Reposición sugerida (CU-I04)»; registra `TRANSFERENCIA_SUGERIDA_APROBADA` en la bitácora.
- Cajero y cliente: 403. Todos los planes (R8).
- Solo lectura salvo la transferencia; nada se guarda de las sugerencias (R6).

## Web

- `modules/gestion_operativa/cu_i04_reposicion/`: servicio y página `/admin/reposicion` (`roleGuard` administrador y
  encargado; acceso desde el dashboard). Controles de ventana y objetivo; tabla de reposición ordenada por urgencia
  (cobertura con «sin movimiento», sugerido, predicción del modelo si hay); tabla de transferencias con «Aprobar» (pide
  confirmación, muestra el comprobante o el error y recalcula); botón «Exportar CSV»; estados vacíos explicativos (AC-9).

## Pruebas

- **Motor:** cobertura y «sin movimiento», umbral del mínimo y del objetivo, cantidad sugerida, exceso, emparejamiento
  déficit–exceso sin repartir dos veces el mismo stock, desempate, origen nunca bajo su mínimo.
- **CU24:** `respetar_minimo` (409) y la elección de temporada (dos temporadas ya no dan 500); las pruebas existentes de
  CU24 siguen en verde.
- **Servicio y HTTP:** filtrado del encargado, 403 por rol, parámetros fuera de rango, CSV.
- **Integración:** dos aprobaciones simultáneas de la misma transferencia no dejan el origen bajo su mínimo (concurrencia
  real, como P2-CU18); los datos de la empresa B no aparecen en FASHION STORE.
- **Web:** servicio y página con payloads literales.

## Riesgos y mitigación

| Riesgo | Mitigación |
| :--- | :--- |
| Tocar CU24, que ya usan otras pantallas. | Cambios compatibles (parámetros opcionales con el comportamiento actual por defecto) y sus pruebas en verde. |
| Datos de prueba pobres. | La guía de prueba incluye registrar stock en otra sucursal con CU24 y alguna venta. |
| Cálculo pesado con muchas filas. | Una consulta agregada por ventas y otra por inventario; el resto en memoria. Suficiente para cientos o pocos miles de filas. |
