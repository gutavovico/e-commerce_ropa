# Requisitos · CU-I03 — Armado de outfits («Completa el look»)   Nivel: 3   Estado: aprobado (2026-12-18)

**ID del cambio:** `CU-I03-outfits`
**Fase SDD:** 1 de 4 (Requisitos). Diseño en `plan.md`, tareas en `tasks.md`, puertas en `checkpoint.md`.
**Fuente:** CU de innovación elegido por el usuario (2026-12-14). No figura en los documentos de los parciales.
**Paquete:** `catalogo` (`cu_i03_outfits`).
**Actores:** Cliente y visitante (web y móvil). Administrador (roles de categoría y looks curados).
**Nivel 3 porque** añade una migración (`0025`: columna en `categorias`, tablas de empresa con RLS) y toca la bolsa.

---

## Problema

El cliente compra prendas sueltas. Ver un look completo (qué ponerse con esa falda) sube el ticket medio y da la
sensación de boutique de alta costura: se vende un estilo, no una prenda.

## Lo que hay en la base (inspeccionado el 2026-12-18)

- **Categorías con nombre libre por tienda** (FASHION STORE: Camisas, Pantalones, Vestidos, Chaquetas, Faldas,
  Accesorios —vacía—, Colección Atelier; Menshopping: Camisetas, Pantalones, Camisas formales…). El sistema no sabe
  qué es «parte de arriba» o «de abajo»: alguien tiene que decirlo.
- **Comprados juntos:** 27 ventas con varias prendas y 60 pares distintos. Es la señal más fiable (comportamiento real).
- **Atributos visuales (CU-I01):** 20 prendas de FASHION STORE tienen color y estampado indexados. Solo en el plan
  Profesional; el resto de tiendas no los tiene.
- **Bolsa (CU11):** se añade una variante (talla + color) por petición.

## Decisiones propuestas (se aprueban con la spec)

| ID | Decisión | Por qué |
| :--- | :--- | :--- |
| O1 | **Rol de cada categoría**, asignado por el administrador: `superior`, `inferior`, `completa` (vestido, enterizo), `abrigo` o `accesorio`. Una categoría sin rol no entra en looks. Una subcategoría hereda el rol de su padre si no tiene uno propio. | Los nombres son libres y distintos por tienda; deducirlos del nombre sería adivinar. |
| O2 | **Estructura de un look:** `superior + inferior` o `completa`, más opcionalmente `abrigo` y `accesorio`. Siempre incluye la prenda que se está viendo. | Combinaciones que tienen sentido; nunca dos partes de abajo. |
| O3 | **Compatibilidad explicable entre dos prendas** (motor de reglas puro): comprados juntos (lo que más pesa), misma colección, y armonía de color si ambas tienen atributos visuales (neutros —negro, blanco, beige, gris— combinan con todo; como máximo una prenda estampada por look). Cada look dice por qué («Otros clientes las compraron juntas», «Misma colección», «Colores que combinan»). | Verificable, sin datos inventados; mejora con cada venta. |
| O4 | **Solo prendas activas y con stock** en alguna sucursal de la tienda. | No proponer algo que no se puede comprar. |
| O5 | **Sin llamada a una IA por visita** (P1): la parte «inteligente» son las compras conjuntas y los atributos visuales de CU-I01 (extraídos con Gemini). | Ver una prenda no debe costar una llamada de pago ni segundos de espera. |
| O6 | **Looks curados** por el administrador (nombre y 2–4 prendas que cumplan O2). Si la prenda vista está en un look curado y activo, ese look sale primero. | El criterio de la estilista de la tienda pesa más que el algoritmo. |
| O7 | **Añadir el look a la bolsa** (P2): cada prenda con talla y color elegibles, la talla **preseleccionada con el asesor (CU-I02)** cuando hay recomendación; se añade prenda por prenda con la bolsa actual (CU11) e informa de las que no se pudieron añadir (sin stock en esa talla). Exige sesión. | Reutiliza la bolsa y el asesor; no inventa tallas. |
| O8 | **Todos los planes** (P3). | No usa servicios de pago. |

---

## Comportamiento (EARS)

### Cliente / visitante
- **AC-1** Cuando se abre el detalle de una prenda cuya categoría tiene rol, el sistema deberá mostrar hasta 3 looks
  que la incluyan, cada uno con sus prendas (imagen, nombre, precio), el precio total del look y los motivos.
- **AC-2** Si la prenda está en un look curado activo, entonces ese look deberá salir primero, marcado como
  «Propuesto por la tienda».
- **AC-3** Ningún look deberá incluir dos prendas del mismo rol, una prenda sin stock, una inactiva o más de una prenda
  estampada (cuando se sabe por los atributos visuales).
- **AC-4** Si no hay ninguna combinación válida (o la categoría no tiene rol), entonces no se mostrará la sección.
- **AC-5** Cuando el cliente pulsa «Añadir el look a la bolsa», el sistema deberá mostrar cada prenda con selector de
  talla (preseleccionada con CU-I02 si la hay) y color, y al confirmar añadir cada una a la bolsa; al terminar deberá
  decir cuántas se añadieron y cuáles no, con el motivo del backend.
- **AC-6** Un visitante ve los looks, pero para añadirlos a la bolsa se le pide iniciar sesión.
- **AC-7** Pulsar una prenda del look abre su detalle.

### Administrador
- **AC-8** El administrador deberá poder asignar o quitar el rol de cada categoría.
- **AC-9** El administrador deberá poder crear, editar, activar/desactivar y borrar looks curados; el sistema deberá
  rechazar un look que no cumpla O2 (422) o con prendas de otra empresa.
- **AC-10** Encargado, cajero y cliente no podrán gestionar roles ni looks (403).

### Datos
- **AC-11** Looks, compras conjuntas y roles son solo de la empresa del portal (RLS).

## Fuera de alcance
- Probar el look completo en el vestidor virtual (CU10) de una vez.
- Calzado: no hay categorías de calzado en los catálogos actuales; el rol `accesorio` cubre complementos si se crean.
- Descuento por comprar el look completo.

## Preguntas resueltas (usuario, 2026-12-18)
- **P1** Sin llamada a una IA por visita (O5).
- **P2** «Añadir el look a la bolsa» como en O7: tallas preseleccionadas con el asesor (CU-I02) y editables.
- **P3** En todos los planes.

## Riesgos
- **Catálogo pequeño:** con pocas prendas por rol habrá pocos looks; la sección se oculta antes que mostrar algo
  incoherente (AC-4).
- **Sin roles asignados no hay looks:** tras desplegar, el administrador de cada tienda debe asignarlos (se indica en el
  panel y en la guía de prueba).
- **Migración sobre `categorias`**, que el código desplegado escribe: columna nueva **nula**.
