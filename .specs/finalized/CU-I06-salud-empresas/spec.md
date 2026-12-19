# Requisitos · CU-I06 — Panel de salud de empresas SaaS   Nivel: 3   Estado: aprobado (2026-12-19)

**Actor:** super administrador. **Paquete:** `plataforma`. CU de innovación: no tiene flujo en los documentos de los
parciales; esta spec lo define.

## Problema
El panel del super administrador (P2-CU05) muestra **totales acumulados** por empresa (ventas, empleados, sucursales).
No responde a lo que importa en un SaaS: **qué empresa está en riesgo de irse** y **cuál está lista para subir de plan**.
Una tienda con 50 ventas el año pasado y ninguna este mes aparece igual de «sana» que una que vende cada día.

## Lo que hay en la base (inspeccionado el 2026-12-19, solo lectura)
- `ventas.fecha_venta`, `estado`, `total`: actividad comercial con fecha.
- `usuarios.ultimo_acceso` (empleados con `id_tenant`): último ingreso del personal.
- `bitacora.creado_en` por `id_tenant`: actividad operativa.
- `suscripciones` (`estado`, `fecha_vencimiento`) + `planes` (`precio_mensual`, `max_sucursales_activas`,
  `max_empleados`) e `historial_suscripcion` (eventos de cambio).
- `productos.activo`, `sucursales`. No hay tabla de cobros de suscripción: el ingreso mensual se estima con
  `planes.precio_mensual` de la suscripción vigente (se rotula como «ingreso mensual por plan», no como cobrado).
- Hoy hay 2 empresas (FASHION STORE y Menshopping): el panel debe funcionar con pocas y sin datos.

## Decisiones propuestas

| ID | Decisión | Por qué |
| :--- | :--- | :--- |
| R1 | **Puntaje de salud 0–100 por empresa**, calculado al consultar (sin tabla nueva) por un motor puro con 4 señales: **actividad comercial** (ventas pagadas de los últimos 30 días frente a los 30 anteriores), **uso del personal** (días desde el último acceso de un empleado), **actividad operativa** (eventos de bitácora en 30 días) y **suscripción** (días hasta el vencimiento; vencida = 0). Pesos 35/25/15/25. | Una cifra comparable; reglas explicables. |
| R2 | **Semáforo:** sana ≥ 70, en observación 40–69, en riesgo < 40. Cada empresa muestra **los motivos** («sin ventas en 30 días», «la suscripción vence en 5 días», «ningún empleado entra desde hace 21 días»). | El puntaje sin motivo no sirve para actuar. |
| R3 | **Oportunidad de subir de plan:** uso ≥ 80 % de un límite del plan (sucursales activas o empleados), leído de `planes` (nunca constantes). | La otra decisión comercial del SaaS. |
| R4 | **Resumen de la plataforma:** empresas por semáforo, ingreso mensual por plan (en la moneda de la plataforma, rotulado como estimado por plan), suscripciones que vencen en 15 días y tendencia de ventas de la plataforma. | Vista de conjunto en un vistazo. |
| R5 | **Detalle por empresa:** señales con su valor real, ventas por semana (8 semanas) y uso frente a límites del plan. Desde el detalle se llega a las acciones que ya existen (suspender, cambiar plan) — sin acciones nuevas. | Reusa P2-CU05/CU07. |
| R6 | Una empresa **dada de baja** no puntúa (se lista aparte); una empresa **nueva** (< 30 días) se marca «nueva» y la señal comercial no la penaliza. | No castigar lo que aún no pudo pasar. |
| R7 | **Solo web**, pestaña «Salud» del panel `/admin/plataforma`. Solo `super_administrador` (modo plataforma). | El super administrador no opera en el móvil. |
| R8 | **Sin migración.** Todo se calcula con consultas de solo lectura en modo plataforma. | Cero riesgo en producción. |

## Comportamiento (EARS)
- **AC-1** Cuando el super administrador abre la pestaña «Salud», el sistema deberá mostrar cada empresa activa o
  suspendida con su puntaje, semáforo y motivos, ordenadas de peor a mejor.
- **AC-2** El puntaje deberá salir solo de datos reales; una empresa sin ventas, sin accesos o sin bitácora puntúa
  bajo en esa señal, nunca con un valor inventado.
- **AC-3** Cuando una empresa use ≥ 80 % de un límite de su plan, el sistema deberá marcarla como oportunidad de
  subir de plan con el límite y el uso.
- **AC-4** El resumen deberá mostrar el conteo por semáforo, el ingreso mensual estimado por plan y las suscripciones
  que vencen en 15 días.
- **AC-5** El detalle de una empresa deberá mostrar sus señales, las ventas de las últimas 8 semanas y el uso frente a
  los límites.
- **AC-6** Las empresas dadas de baja no puntúan; las creadas hace < 30 días se rotulan «nueva» sin penalización
  comercial.
- **AC-7** Cualquier rol distinto de `super_administrador` recibe 403; las fechas usan la hora de Bolivia
  (`core/tiempo.py`) y los importes, `formatear_importe`/pipe `importe`.

- **AC-8** El panel deberá actualizarse solo, sin recargar la página, mientras esté abierto y visible (cada 60 s),
  mostrando la hora del último dato; un fallo de red no deberá vaciarlo.

## Fuera de alcance
- Acciones automáticas (correos a la empresa, suspensiones): el panel informa, el super administrador decide.
- Predicción con ML del abandono (no hay historial suficiente con 2 empresas).
- Móvil.
- Aviso en bandeja al super administrador cuando una empresa pasa a «en riesgo» (P3).

## Preguntas resueltas (usuario, 2026-12-19)
- **P1** Señales, pesos 35/25/15/25 y umbrales 70/40 aprobados (R1, R2).
- **P2** Solo web, pestaña «Salud» del panel del super administrador (R7).
- **P3** Sin aviso al super administrador: queda fuera de alcance.
- **P4** Sí, incluye la oportunidad de subir de plan (R3).

## Riesgos
- **Pocas empresas y pocos datos:** el panel debe verse bien con 2 empresas y con señales en cero.
- **Coste de las consultas:** agregados por empresa en una consulta por señal (no N+1); con pocas empresas es inmediato.
