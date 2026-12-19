# Tareas · CU-I06 — Panel de salud de empresas SaaS   Estado: aprobado (2026-12-19)

## Bloque 1 · Backend
- [x] **T-01 · Motor puro** (`motor.py`): cuatro señales, pesos 35/25/15/25, semáforo 70/40, motivos, empresa nueva y
  oportunidad de plan. Verificación: `test_cu_i06_motor.py` con los casos límite. *Hecho: 22 pruebas.*
- [x] **T-02 · Repositorio** de solo lectura, una consulta agregada por señal. Verificación: integración contra
  `pruebas-multitenant` comparada con conteos SQL independientes. *Hecho: los empleados se cuentan con la regla de
  P2-CU12 (`ROLES_EMPLEADO`); el detalle lee la moneda de la empresa (`configuracion_tenant`).*
- [x] **T-03 · Servicio, esquemas y router** (`GET /plataforma/salud` y `/salud/{id_tenant}`) con
  `exigir_super_administrador`. Verificación: pruebas de servicio y HTTP (403 para el resto de roles, 404 de empresa
  inexistente, importes como cadena). *Hecho: 11 pruebas. Desviación: una empresa suspendida puntúa, con el motivo
  «Empresa suspendida» delante.*
- [x] **T-04 · Cierre backend:** suite completa, integración y guardas; captura del payload literal en pruebas.
  *Hecho: 1163 unitarias, integración de CU-I06 y guardas en verde; payload capturado. En pruebas y producción los
  planes Básico y Profesional valen 0,00, así que el ingreso estimado real es 0,00 (dato real, no fallo).*

## Bloque 2 · Web
- [x] **T-05 · `SaludEmpresasService`** y modelos. Verificación: spec con el payload literal. *Hecho, en el módulo propio
  `modules/plataforma/cu_i06_salud_empresas/`. Desviación: el payload mostró `monto_30` sin decimales; el backend ahora
  lo redondea a centavos.*
- [x] **T-06 · Pestaña «Salud»**: resumen, tabla ordenada con semáforo, motivos y «Subir de plan», detalle con ventas
  semanales y uso del plan, y estado vacío. Verificación: spec del componente y del panel. *Hecho: componente `app-salud-empresas` montado como «Respaldos».*
- [x] **T-07 · Actualización automática** cada 60 s con la pestaña visible, silenciosa, con «Actualizado a las HH:MM»
  y conservando los datos ante un fallo (AC-8). Verificación: spec con temporizador falso. *Hecho: «Actualizado a las HH:MM» usa la hora del dato
  (`generado_en`) en hora de Bolivia; al cerrar la pestaña el componente se destruye y el temporizador se detiene.*
- [x] **T-08 · Cierre web:** `tsc`, `ng test`, `ng build`, guardas. *Hecho: 826 pruebas web; backend de plataforma 165.*

## Cierre del cambio
- [x] **T-09 · Guía de prueba** paso a paso, con los usuarios que tienen acceso.
- [x] **T-10 · Documentación:** `CHANGELOG.md`, spec permanente, `CLAUDE.md`, promoción a `finalized`, push y PR.
  Sin migración.

*T-09/T-10 hechas (2026-12-19): el usuario probó la pestaña con una compra de prueba en la rama de pruebas (FS-2026-000021) y vio la actualización automática. Sin migración.*
