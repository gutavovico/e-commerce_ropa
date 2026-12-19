# Especificación Técnica Permanente: Panel de salud de empresas SaaS — CU-I06

**Fuente:** CU de innovación elegido por el usuario (2026-12-19); no figura en los documentos de los parciales.
Decisiones:
- P1: señales y pesos 35/25/15/25 con umbrales 70/40.
- P2: solo web.
- P3: sin aviso al super administrador.
- P4: con oportunidad de subir de plan.
- Al aprobar el diseño: el panel se actualiza solo.

**Actor:** super administrador. **Paquete de Dominio:** `plataforma`.
**Backend:** `app/modules/plataforma/cu_i06_salud_empresas/` (`motor.py` puro, `repositorio.py`, `servicio.py`,
`router.py`, `esquemas.py`). Sin migración.
**Frontend:** `src/app/modules/plataforma/cu_i06_salud_empresas/` (`SaludEmpresasService`, componente
`app-salud-empresas`), pestaña «Salud» de `superadmin-panel`.
**Mobile:** no aplica.

## Reglas
- **Puntaje 0–100** calculado al consultar, con cuatro señales:
  - **Comercial (35):** ventas pagadas de los últimos 30 días frente a los 30 anteriores. Sin ventas vale 0; sin
    ventas en los 30 anteriores, completo.
  - **Personal (25):** último `ultimo_acceso` de un empleado (`ROLES_EMPLEADO`). Baja lineal hasta 0 a los 30 días; si
    nadie ha entrado nunca, 0.
  - **Operativa (15):** eventos de bitácora en 30 días; 20 o más cuentan como actividad completa.
  - **Suscripción (25):** la suscripción más reciente, vigente con la regla de P2-CU05. Vencida o inexistente vale 0;
    con 30 días o más hasta el vencimiento, completo.
- **Semáforo:** sana ≥ 70 · observación 40–69 · riesgo < 40.
- **Motivos legibles** por cada señal baja.
- **Casos especiales:**
  - Una empresa suspendida puntúa, con «Empresa suspendida» como primer motivo.
  - Una empresa de baja no puntúa (semáforo `baja`).
  - Una empresa con menos de 30 días no se penaliza por ventas.
- **Subir de plan:** uso ≥ 80 % de `max_sucursales_activas` o de `max_empleados`, leídos de `planes`. Un límite nulo
  significa sin límite.
- **Resumen:**
  - conteo por semáforo;
  - ingreso mensual **estimado** (suma de `precio_mensual` de las suscripciones vigentes, en BOB; no es lo cobrado);
  - suscripciones que vencen en 15 días;
  - ventas de la plataforma en 30 días frente a los 30 anteriores.
- **Detalle:**
  - señales crudas;
  - ventas de las últimas 8 semanas (lunes a domingo) en la moneda de la empresa;
  - uso frente a los límites del plan.
- **Actualización automática (AC-8):**
  - cada 60 s mientras la pestaña está abierta y el documento visible, y al volver a hacerse visible;
  - silenciosa: ante un fallo conserva los datos y muestra un aviso;
  - «Actualizado a las HH:MM» usa la hora de Bolivia del dato (`generado_en`).

## API (solo `super_administrador`, modo plataforma)
- `GET /api/v1/plataforma/salud` → `{resumen, empresas[]}`, ordenadas de peor a mejor y con las de baja al final.
- `GET /api/v1/plataforma/salud/{id_tenant}` → `{empresa, senales, moneda, ventas_semanales[], generado_en}`. Si la
  empresa no existe, 404 `EMPRESA_NO_ENCONTRADA`.
- Cualquier otro rol recibe 403. Los importes viajan como cadena decimal.

## Pruebas
- Backend: `tests/modules/plataforma/test_cu_i06_motor.py`, `test_cu_i06_salud_empresas.py` y la integración
  `test_cu_i06_panel_de_salud_real_coincide_con_conteos_sql`.
- Web: `salud-empresas.service.spec.ts`, `salud-empresas.component.spec.ts` (temporizador falso) y el panel.
