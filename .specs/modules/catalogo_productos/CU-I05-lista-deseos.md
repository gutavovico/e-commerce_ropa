# Especificación Técnica Permanente: Lista de deseos con alertas — CU-I05

**Fuente:** CU de innovación elegido por el usuario (2026-12-18); no figura en los documentos de los parciales.
Decisiones: P1 bandeja + push, sin correo · P2 revisión cada hora con la tarea programada · P3 web y móvil · P4 todos
los planes · R9 (2026-12-19) aviso de promociones con cupón.
**Paquete de Dominio:** `catalogo`.
**Backend:** `app/modules/catalogo/cu_i05_lista_deseos/` (`motor.py` puro, `repositorio.py`, `servicio.py`,
`router.py`, `esquemas.py`) · `ListaDeseoORM` en `catalogo/modelos.py` · migración `0026_lista_deseos`.
**Frontend:** `src/app/modules/catalogo/cu_i05_lista_deseos/` (`ListaDeseosService`, hoja `/{codigo}/lista-deseos`);
el corazón de catálogo, búsqueda, inicio y detalle usa ese servicio.
**Mobile:** `lib/src/modulos/catalogo/cu_i05_lista_deseos/` (`ListaDeseosBloc.instancia`, `BotonDeseo`,
`PantallaListaDeseos` desde Perfil).

## Reglas
- **R1** Lista en el servidor, por cliente y tienda (`cliente_tenant`, RLS), con talla opcional. Solo clientes
  (empleados 403); un cliente no registrado en la tienda recibe 403 `CLIENTE_NO_REGISTRADO`.
- **R2** Al guardar se fijan el precio vigente (precio base menos la promoción de catálogo de mayor porcentaje, la regla
  de CU07) y el stock actual: no se avisa de lo que ya era cierto. Cambiar la talla reinicia el estado de stock.
- **R3** «Volvió tu talla»: la talla deseada (o cualquier variante, sin talla) pasa de 0 a stock en una sucursal activa.
- **R4** «Bajó de precio»: el precio vigente baja respecto al último observado; una subida no avisa, pero actualiza.
- **R5** Bandeja (`avisos_cliente`) + push tras el commit; el cliente desactiva avisos por prenda o todos.
- **R6** Revisión horaria `POST /api/v1/lista-deseos/revisar-alertas` (`X-Tareas-Token`), por empresa disponible y con
  commit por empresa; idempotente.
- **R9** Las promociones de CU27 no cambian el precio del catálogo. Una promoción activa, vigente, **con cupón** y con
  usos disponibles que alcanza la prenda (producto, su categoría o una categoría padre, o global) se avisa una vez por
  promoción y prenda (`promociones_avisadas`), con descuento, fecha de fin y cupón. Sin cupón no se avisa: no se
  canjea en ningún pago. Con avisos desactivados no se anota.
- **Cero datos inventados:** «guardados» del detalle = número real de listas con la prenda; perfiles con el total real.

## API (`/api/v1/lista-deseos`, rol cliente)
`GET ""` lista · `GET /ids` · `PUT /{id_producto}` `{id_talla?}` · `DELETE /{id_producto}` (204) ·
`PATCH /{id_producto}/alertas` · `PATCH /alertas` (todas) · `POST /revisar-alertas` (token de tareas).
Importes como cadena decimal y moneda de la tienda.

## Datos (`0026`)
`lista_deseos(id_deseo, id_tenant, id_cliente, id_producto, id_talla, alertas, precio_referencia, precio_observado,
con_stock, promociones_avisadas INTEGER[], creado_en)`; `UNIQUE (id_tenant, id_cliente, id_producto)`; FK compuestas a
`cliente_tenant` y `productos` con `ON DELETE CASCADE`; política `aislamiento_tenant`. `avisos_cliente.tipo` admite
`deseo_stock`, `deseo_precio` y `deseo_promocion`.

## Pruebas
`tests/modules/catalogo/test_cu_i05_motor.py`, `test_cu_i05_lista_deseos.py`, integración
`test_cu_i05_alertas_reales_sin_duplicar_y_aisladas_por_empresa`; web `lista-deseos.*.spec.ts`; móvil
`test/lista_deseos_test.dart`.
