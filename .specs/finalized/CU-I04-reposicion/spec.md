# Requisitos · CU-I04 — Reposición inteligente y transferencias entre sucursales   Nivel: 3   Estado: aprobado (2026-12-18)

**ID del cambio:** `CU-I04-reposicion`
**Fase SDD:** 1 de 4 (Requisitos). Diseño en `plan.md`, tareas en `tasks.md`, puertas en `checkpoint.md`.
**Fuente:** CU de innovación elegido por el usuario (2026-12-14). No figura en los documentos de los parciales.
**Paquete:** `gestion_operativa` (`cu_i04_reposicion`), junto al inventario (CU24).
**Actores:** Administrador (todas las sucursales) y encargado de sucursal (las suyas).
**Nivel 3 porque** mueve inventario (ejecuta transferencias con kardex) y toca autorización por sucursal.

---

## Problema

El inventario se mira sucursal por sucursal. Nadie ve a tiempo que una sucursal se queda sin una talla mientras otra
tiene esa misma talla parada, ni cuánto pedir al proveedor. Resultado: quiebres de stock y ropa inmóvil a la vez.

## Lo que hay en la base (inspeccionado el 2026-12-18)

- **Transferencia atómica ya existente (CU24):** mueve una variante de una sucursal a otra y deja en el kardex la
  salida y la entrada (`transferencia_salida` / `transferencia_entrada`). CU-I04 la **reutiliza**: nunca escribe stock
  por su cuenta.
- `inventario_sucursal` tiene `cantidad_disponible`, `cantidad_reservada`, `stock_minimo` y `stock_alerta`.
- **Modelo de aprendizaje automático (P2-CU23/CU24):** guarda en `predicciones_ml` la demanda esperada por prenda y
  sucursal; en `pruebas-multitenant` hay **0 modelos entrenados**.
- **Datos de prueba pobres:** todo el inventario de FASHION STORE está en 1 de sus 4 sucursales y hay 2 ventas pagadas
  en 60 días. Para ver transferencias hará falta registrar stock en otras sucursales con el flujo normal de CU24.

## Decisiones propuestas (se aprueban con la spec)

| ID | Decisión | Por qué |
| :--- | :--- | :--- |
| R1 | **Demanda = ventas reales** de cada variante en cada sucursal en una ventana reciente (por defecto 30 días). Si hay un modelo de ML **activo** con predicción para esa prenda y sucursal, se muestra al lado como referencia, sin sustituir a las ventas. | Las ventas son el dato real que siempre existe; el modelo hoy no tiene predicciones y no debe inventarse una. |
| R2 | **Cobertura** = unidades disponibles ÷ ventas diarias promedio. Sin ventas en la ventana, la cobertura es «sin movimiento» (no infinita ni cero). | Explicable y verificable. |
| R3 | **Sugerencia de reposición** (al proveedor) cuando la disponibilidad está en o bajo el `stock_minimo`, o la cobertura es menor que el objetivo (por defecto 14 días). Cantidad = lo necesario para cubrir el objetivo y no quedar bajo el mínimo. **Es informativa**: no crea pedidos ni ingresos (el ingreso de mercadería sigue siendo CU24 cuando llega). Se puede exportar a CSV. | No existe módulo de compras; inventar uno está fuera de alcance. |
| R4 | **Sugerencia de transferencia** cuando, para la misma variante, una sucursal tiene **exceso** (cobertura por encima de 2× el objetivo, o sin ventas y por encima de su mínimo) y otra tiene **déficit** (R3). Cantidad = la menor entre el exceso y el déficit. El origen nunca queda bajo su mínimo. | Aprovechar stock parado antes de comprar. |
| R5 | **Ejecutar una transferencia** = aprobarla: se llama al servicio de transferencia de CU24 (stock con `SELECT … FOR UPDATE`, kardex en la misma transacción). Si el stock cambió y ya no alcanza, 409 y no se mueve nada. | Una sola forma de mover stock en el sistema. |
| R6 | **Sin tablas nuevas ni migración:** las sugerencias se calculan al pedirlas; lo aprobado queda en el kardex (CU24) y en la bitácora. Ventana y días objetivo son parámetros de la consulta (con los valores por defecto de R1/R3). | Menos superficie; no hay estado que mantener sincronizado. |
| R7 | **Encargado:** solo ve sus sucursales autorizadas y solo puede ejecutar transferencias cuyo **origen** es una de ellas (es quien entrega). El administrador, todas. Cajero y cliente: 403. | RN07 (P2-CU03): el encargado opera en sus sucursales. |
| R8 | **Todos los planes.** | No usa servicios de pago. |

---

## Comportamiento (EARS)

- **AC-1** Cuando el administrador o el encargado abre la reposición, el sistema deberá listar, por sucursal y variante
  con riesgo (R3), la disponibilidad, el mínimo, las ventas de la ventana, la cobertura en días y la cantidad sugerida
  a pedir, ordenadas por urgencia (menor cobertura primero).
- **AC-2** Si existe un modelo de ML activo con predicción para la prenda y la sucursal, el sistema deberá mostrarla
  como referencia (R1); si no, no mostrará nada en su lugar.
- **AC-3** El sistema deberá listar las transferencias sugeridas (R4) con origen, destino, variante, cantidad y el motivo
  («Equipetrol tiene 9 sin ventas en 30 días; Centro se queda sin stock en 3 días»).
- **AC-4** Cuando el usuario aprueba una transferencia sugerida, el sistema deberá moverla con el servicio de CU24 y
  registrarla en el kardex y en la bitácora; la lista deberá recalcularse.
- **AC-5** Si al aprobar el origen ya no tiene stock suficiente o quedaría bajo su mínimo, entonces el sistema deberá
  responder 409 sin mover nada.
- **AC-6** El encargado solo deberá ver sus sucursales y solo podrá aprobar transferencias con origen en una de ellas
  (403 en otro caso). Cajero y cliente: 403.
- **AC-7** El usuario deberá poder cambiar la ventana (7–90 días) y los días objetivo (7–60) y exportar la reposición
  sugerida a CSV.
- **AC-8** Todo se calcula solo con datos de la empresa del contexto (RLS).
- **AC-9** Sin ventas ni riesgo, el sistema deberá mostrar un estado vacío explicativo, nunca cifras inventadas.

## Fuera de alcance
- Crear pedidos a proveedores o ingresos de mercadería (sigue siendo CU24 al recibirla).
- Ejecutar automáticamente las transferencias sin aprobación.
- Entrenar el modelo de ML desde esta pantalla (es P2-CU23/CU24).
- Móvil: la reposición es una tarea de oficina; solo web (P3).

## Preguntas resueltas (usuario, 2026-12-18)
- **P1** Demanda por ventas reales; la predicción del modelo de ML solo como referencia (R1).
- **P2** Ventana de 30 días y cobertura objetivo de 14 días por defecto, ajustables en la pantalla.
- **P3** Solo web.
- **P4** Todos los planes.

## Riesgos
- **Pocos datos de prueba:** con todo el stock en una sucursal y 2 ventas, la demo mostrará sobre todo «sin
  movimiento». Para enseñar transferencias habrá que registrar stock en otras sucursales (flujo normal de CU24) y
  algunas ventas.
- **Concurrencia al aprobar:** dos personas aprobando la misma transferencia; lo resuelve el bloqueo de CU24 (R5).
