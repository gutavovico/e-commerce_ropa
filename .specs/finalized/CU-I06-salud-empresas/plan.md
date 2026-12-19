# Diseño · CU-I06 — Panel de salud de empresas SaaS   Nivel: 3   Estado: aprobado (2026-12-19)

## Hallazgos que condicionan el diseño
- El super administrador ya opera en **modo plataforma** con `exigir_super_administrador`
  (`plataforma/dependencias.py`): ve todas las empresas a pesar de la RLS. Se reutiliza tal cual.
- `cu05_empresas_supervision` ya calcula indicadores por empresa, pero con una consulta por empresa e indicador. CU-I06
  no lo toca: tiene su propio repositorio con **una consulta agregada por señal** (`GROUP BY id_tenant`).
- `planes.precio_mensual` está en la moneda de la plataforma (BOB, como en P2-CU09/CU10); `max_empleados` nulo = sin
  límite.
- Sin migración (R8).

## Backend · `plataforma/cu_i06_salud_empresas/`
- **`motor.py` (puro)**
  - `Senales(ventas_30, ventas_30_previos, dias_sin_acceso | None, eventos_30, dias_para_vencer | None, es_nueva)`.
  - `puntuar(s) -> Salud(puntaje, semaforo, motivos, componentes)`:
    - comercial (35): `ventas_30 == 0` → 0; si hay 30 previos, `min(1, ventas_30 / ventas_30_previos)`; si no, 1.
      Empresa nueva: la señal vale lo máximo (R6).
    - personal (25): 0 días → 1 … ≥ 30 días o nunca → 0 (lineal).
    - operativa (15): `min(1, eventos_30 / 20)`.
    - suscripción (25): vencida o sin suscripción → 0; ≥ 30 días → 1; lineal entre medias.
    - semáforo: `sana` ≥ 70, `observacion` 40–69, `riesgo` < 40. Motivos en español por cada componente bajo.
  - `oportunidad(uso, limite) -> bool`: `limite` no nulo y `uso / limite ≥ 0,8`.
- **`repositorio.py`** (SQL de solo lectura, una consulta por señal y todas las empresas a la vez)
  - ventas pagadas por empresa en `[hoy-30, hoy)` y `[hoy-60, hoy-30)`, con número e importe (los estados de pagada
    son los mismos que P2-CU05);
  - último `ultimo_acceso` de empleados activos;
  - eventos de `bitacora` en 30 días;
  - suscripción más reciente con su plan (límites y precio);
  - sucursales activas y empleados activos (para el uso del plan);
  - ventas por semana de una empresa (8 semanas, para el detalle).
- **`servicio.py`** — `SaludEmpresasServicio.panel(db)` y `.detalle(db, id_tenant)`. Fechas con `core/tiempo.py`.
- **`router.py`** — `GET /api/v1/plataforma/salud` y `GET /api/v1/plataforma/salud/{id_tenant}`, ambos con
  `exigir_super_administrador`. Importes en `Decimal` (cadena JSON).
- **`esquemas.py`**:
  - `ResumenSaludOut` con `por_semaforo`, `ingreso_mensual_estimado`, `moneda`, `vencen_15_dias` y la tendencia de
    ventas (30 días frente a los 30 anteriores);
  - `EmpresaSaludOut` con `id_tenant`, `codigo`, `nombre`, `estado`, `plan`, `puntaje`, `semaforo`, `motivos[]`,
    `es_nueva`, `oportunidad_plan` y `componentes{}`;
  - `DetalleSaludOut` con las señales crudas, `ventas_semanales[]` y `uso_plan[]` (`recurso`, `uso`, `limite`).

## Web · `modules/plataforma/superadmin/`
- `SaludEmpresasService` (signals; reemplaza el estado con la respuesta).
- Componente `salud-empresas` dentro de la pestaña nueva **«Salud»** de `superadmin-panel`:
  - tarjetas de resumen;
  - tabla ordenada de peor a mejor, con semáforo, motivos y la etiqueta «Subir de plan»;
  - panel de detalle al pulsar una fila, con barras de ventas semanales y uso del plan;
  - estado vacío;
  - importes con el pipe `importe`.

### Actualización automática (pedido del usuario al aprobar el diseño)
- El panel se **refresca solo cada 60 s** mientras la pestaña «Salud» está abierta y el navegador visible
  (`document.visibilityState`); al volver a la pestaña del navegador se refresca al momento. Si hay un detalle abierto,
  también se refresca.
- El refresco es silencioso: no vacía la tabla ni muestra «Cargando»; un fallo conserva los datos y muestra
  «No se pudo actualizar» con la hora del último dato. Se ve «Actualizado a las HH:MM» (hora de Bolivia).
- El temporizador se detiene al salir de la pestaña o destruir el componente (`DestroyRef`). Sin WebSocket: el backend
  no tiene canal de tiempo real y las señales cambian a escala de minutos.

## Pruebas
- Motor: casos límite de cada señal, empresa nueva, vencida, semáforo y oportunidad (con límite nulo).
- Servicio y HTTP con repositorio simulado; 403 para administrador, encargado, cajero y cliente.
- Integración contra `pruebas-multitenant`: el panel real ve las dos empresas, con señales coherentes con
  conteos SQL independientes.
- Web: spec del servicio y del componente con payload literal capturado de pruebas; refresco con temporizador falso
  (refresca a los 60 s, no con la pestaña oculta, conserva los datos ante un error, se detiene al destruir).

## Riesgos y mitigación
- **Que la cifra parezca arbitraria:** cada puntaje se muestra con sus componentes y motivos.
- **Que se confunda ingreso estimado con ingreso cobrado:** el rótulo dice «Ingreso mensual estimado (precio del
  plan)».
