# Requisitos · CU-I05 — Lista de deseos con alertas   Nivel: 3   Estado: aprobado (2026-12-18)

**ID del cambio:** `CU-I05-lista-deseos`
**Fase SDD:** 1 de 4 (Requisitos). Diseño en `plan.md`, tareas en `tasks.md`, puertas en `checkpoint.md`.
**Fuente:** CU de innovación elegido por el usuario (2026-12-14). No figura en los documentos de los parciales.
**Paquete:** `catalogo` (`cu_i05_lista_deseos`).
**Actores:** Cliente registrado en la tienda. Sistema (revisión periódica de alertas).
**Nivel 3 porque** añade una tabla de negocio (migración, RLS) y envía avisos al cliente.

---

## Problema

El cliente marca prendas con el corazón, pero la marca **no se guarda**: vive en la memoria de la web y del móvil y se
pierde al recargar o cambiar de dispositivo. Tampoco se le avisa cuando una prenda que quería vuelve a tener su talla o
baja de precio, que es justo cuando compraría.

## Lo que hay en la base (inspeccionado el 2026-12-18)

- **Favoritos solo en memoria:** `CatalogoService.favoritos` (web) y `CatalogoBloc._favoritos` (móvil); el backend
  devuelve siempre `es_favorito=False`. No hay tabla.
- **Dato inventado:** la tarjeta «Wishlist de Temporada» del perfil web dice «12 Prendas guardadas» escrito a mano.
- **Bandeja de avisos (`avisos_cliente`, P2-CU20)** con push (RF37) por `AvisosServicio.crear`. Su columna `tipo` tiene
  un CHECK con 3 valores (`reserva_cancelada`, `reembolso_aceptado`, `reembolso_procesado`): añadir tipos pide migración.
  La bandeja ya se ve en la web (perfil y sincronización) y en el móvil (perfil y sincronización).
- **Precio vigente:** `precio_base` de la prenda menos la promoción activa (CU07, `obtener_promocion_activa`). Las
  promociones empiezan y terminan por fecha, sin ningún evento al cambiar.
- **Tarea programada horaria** (`tareas-programadas.yml`, `X-Tareas-Token`) que hoy vence reservas.

## Decisiones propuestas (se aprueban con la spec)

| ID | Decisión | Por qué |
| :--- | :--- | :--- |
| R1 | **Lista guardada en el servidor**, por cliente y tienda (`cliente_tenant`). El corazón de catálogo, búsqueda y detalle la usa en web y móvil. Opcionalmente se indica la **talla** deseada. | Que sobreviva a recargas y dispositivos. |
| R2 | Al añadir, se guarda el **precio vigente** de ese momento como referencia. | Para saber si después bajó. |
| R3 | **Alerta «volvió tu talla»**: la variante deseada (o, sin talla, cualquier variante) pasa de 0 a ≥ 1 unidad disponible en alguna sucursal activa. | El motivo más común para volver. |
| R4 | **Alerta «bajó de precio»**: el precio vigente baja respecto al último precio avisado (o al de referencia) — por cambio de precio o por una promoción. | El otro motivo de compra. |
| R5 | **Entrega:** aviso en la bandeja existente + push (como hoy). Una alerta por prenda y motivo hasta que la condición vuelva a cambiar (no se repite cada hora). El cliente puede desactivar las alertas de una prenda o todas. | Sin spam; reusa lo que ya existe. |
| R6 | **Detección periódica**: la tarea programada horaria revisa las listas de todas las empresas disponibles. No se engancha a cada punto que mueve stock o precio (hay muchos). | Un solo lugar, robusto; las promociones solo cambian por fecha. |
| R7 | En el perfil (web y móvil), «Mi lista de deseos» con las prendas, su precio actual frente al de referencia y si hay stock de la talla. | Reemplaza el «12 prendas» inventado. |
| R8 | **Todos los planes.** | No usa servicios de pago. |
| R9 | **Alerta «promoción»** (añadida el 2026-12-19 tras la prueba del usuario): las promociones del panel (CU27) no cambian el precio del catálogo, solo se canjean con su **cupón** al pagar, así que R4 no las detecta. Cuando una promoción activa, vigente, con cupón y con usos disponibles alcanza a una prenda de la lista (por la prenda, su categoría o una categoría padre, o toda la tienda), se avisa con el descuento, la fecha de fin y el cupón. Una vez por promoción y prenda. Una promoción **sin cupón** no se avisa: hoy no se aplica en ningún pago y avisarla sería ofrecer un descuento que no existe. | El cliente no tiene otra forma de enterarse del cupón. |

---

## Comportamiento (EARS)

- **AC-1** Cuando el cliente pulsa el corazón en una prenda, el sistema deberá guardarla en su lista de esa tienda (con
  la talla si la eligió) y el corazón deberá verse marcado en catálogo, búsqueda y detalle, en web y móvil, también tras
  recargar o desde otro dispositivo.
- **AC-2** Cuando el cliente vuelve a pulsarlo, el sistema deberá quitarla de la lista.
- **AC-3** El cliente deberá ver su lista en el perfil con precio actual, precio de referencia y disponibilidad de su
  talla; sin prendas, un estado vacío (nunca un número inventado).
- **AC-4** Cuando la talla deseada de una prenda de la lista vuelve a tener stock, el sistema deberá dejar un aviso en
  la bandeja del cliente y enviarle push, una sola vez hasta que se agote de nuevo.
- **AC-5** Cuando el precio vigente de una prenda de la lista baja respecto al último avisado, el sistema deberá avisar
  con el precio anterior y el nuevo, en la moneda de la tienda; una subida no avisa.
- **AC-6** El cliente deberá poder desactivar las alertas de una prenda o todas; sin alertas activas, no se avisa.
- **AC-7** Un visitante sin sesión que pulsa el corazón deberá ser enviado a iniciar sesión; un cliente no registrado
  en la tienda recibe 403 `CLIENTE_NO_REGISTRADO`, como en el carrito.
- **AC-8** La lista y sus avisos pertenecen a la empresa del contexto (RLS): una prenda de otra tienda no se puede
  añadir ni se ve.
- **AC-9** La revisión periódica deberá recorrer todas las empresas disponibles con el token de tareas y ser
  idempotente (dos ejecuciones seguidas no duplican avisos).

- **AC-10** Cuando empieza (o ya existe) una promoción con cupón vigente que alcanza a una prenda de la lista con
  alertas activas, el sistema deberá avisar una sola vez por promoción y prenda con el descuento (porcentaje o importe
  en la moneda de la tienda), la fecha de fin y el cupón; una promoción sin cupón, inactiva, vencida o agotada no avisa.

## Fuera de alcance
- Correo electrónico (el aviso va por bandeja y push).
- Compartir la lista con otras personas.
- Alertas por prendas que no están en la lista (p. ej. novedades de una colección).
- Empleados: la lista es del cliente.

## Preguntas resueltas (usuario, 2026-12-18)
- **P1** Bandeja + push, sin correo (R5).
- **P2** Revisión cada hora con la tarea programada existente (R6).
- **P3** Web y móvil.
- **P4** Todos los planes (R8).

## Riesgos
- **Migración `0026`:** tabla nueva con RLS y nuevos tipos en el CHECK de `avisos_cliente`. Se aplica en producción
  antes del push, con rama de respaldo.
- **Push en pruebas:** sin `google-services.json` el push queda en simulador; la bandeja sí se ve.
