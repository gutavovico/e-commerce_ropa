# Requisitos · CU-I02 — Asesor de talla inteligente   Nivel: 3   Estado: aprobado (2026-12-14)

**ID del cambio:** `CU-I02-asesor-talla`
**Fase SDD:** 1 de 4 (Requisitos). Diseño en `plan.md`, tareas en `tasks.md`, puertas en `checkpoint.md`.
**Fuente:** CU de innovación elegido por el usuario (2026-12-14). No figura en los documentos de los
parciales: el flujo se define aquí.
**Paquete:** `catalogo` (`cu_i02_asesor_talla`); las medidas del cliente, en `autenticacion_seguridad` (perfil, CU04).
**Actores:** Cliente (web y móvil). Administrador (guía de tallas y prendas con problemas de calce).
**Nivel 3 porque** añade una migración (`0024`: columnas nuevas en `clientes` y una tabla de empresa con
RLS para la guía de tallas) y guarda datos corporales del cliente.

---

## Problema

La talla es la primera causa de cambios en moda online. Hoy el cliente elige talla a ciegas: la «Guía de
tallas» del detalle es un enlace muerto y la de Buscar, un texto fijo. Cada cambio por talla cuesta
logística y deja stock bloqueado.

## Lo que hay en la base (inspeccionado el 2026-12-14)

- **Tallas globales en dos sistemas:** letras `XS…XXL` y números `36…44`, más `Única`, ordenadas por `orden`.
- `clientes.talla_preferida` existe (texto libre del registro y del perfil); no hay medidas corporales.
- **Señal real de calce:** `cambio_prenda_detalle` (P2-CU18) guarda la variante devuelta y la nueva. Un cambio
  de la misma prenda a otra talla dice si a esa persona le quedó chica o grande.
- **Pocos datos:** en `pruebas-multitenant` hay 0 cambios y 102 líneas de venta. Un modelo de aprendizaje
  automático no tendría con qué entrenar; por eso el asesor es un **motor de reglas explicable** que mejora a
  medida que entran cambios (ver A1).

## Decisiones propuestas (se aprueban con la spec)

| ID | Decisión | Por qué |
| :--- | :--- | :--- |
| A1 | **Reglas explicables, no ML.** La talla sale de la primera fuente disponible, en este orden: (1) medidas del cliente + guía de tallas de la empresa para la categoría; (2) tallas que el cliente compró **y no cambió** en esa categoría; (3) su `talla_preferida`. Después se ajusta con el calce de la prenda (A4). Cada recomendación dice de dónde sale. | Con 0 cambios y ~100 ventas, un modelo entrenado inventaría patrones. Las reglas son verificables y no requieren IA. |
| A2 | **Confianza en tres niveles** (alta, media, baja) según la fuente y la cantidad de datos, nunca un porcentaje. | Un «85 % de acierto» sin datos que lo midan sería un dato inventado. |
| A3 | **Medidas opcionales del cliente** (altura, busto, cintura y cadera, en cm) en `clientes`, que es global: valen para todas las tiendas. Las edita desde su perfil y puede borrarlas. | Son datos de la persona, no de una empresa. |
| A4 | **Calce de cada prenda** calculado de los cambios por talla de todos sus clientes: si al menos 3 cambios y dos tercios van a una talla mayor, la prenda «talla pequeño» y se sube una talla (al revés si van a menor). | Es la señal que pidió el CU («aprende de cada cambio») y sale de datos reales de P2-CU18. |
| A5 | **Guía de tallas por empresa y categoría:** el administrador define, para cada talla, rangos de busto, cintura y cadera (cm). Sin guía para una categoría, la fuente (1) no aplica. | Cada marca tiene su patronaje; FASHION STORE y Menshopping no miden igual. |
| A6 | **Solo se recomienda una talla que la prenda tenga** como variante activa, del mismo sistema (letras o números). Nunca se convierte una talla de letras en número sin la guía. | Recomendar una talla que no existe o un sistema que la prenda no usa sería inventar. |
| A7 | **Disponible en todos los planes** (sin funcionalidad de plan nueva). | No llama a servicios de pago; mejora la conversión de cualquier tienda. Pregunta abierta P1. |

---

## Comportamiento (EARS)

### Cliente
- **AC-1** Cuando un cliente con sesión abre el detalle de una prenda con varias tallas, el sistema deberá
  mostrar «Tu talla recomendada: M» con la confianza (alta, media o baja) y el motivo en una línea
  («Según tus medidas y la guía de Vestidos», «Según las 3 blusas que compraste en talla M»…).
- **AC-2** Si la prenda tiene calce marcado (A4), entonces el sistema deberá ajustar la talla una posición y
  añadir el motivo («Esta prenda talla pequeño: 4 de 5 clientes la cambiaron por una talla mayor»).
- **AC-3** Si no hay ninguna fuente (sin medidas con guía, sin historial en la categoría y sin talla
  preferida), entonces el sistema no deberá recomendar talla y deberá invitar a completar las medidas.
- **AC-4** Si la talla calculada no existe entre las variantes activas de la prenda o es de otro sistema,
  entonces el sistema deberá pasar a la siguiente fuente; si ninguna sirve, actuar como AC-3.
- **AC-5** Al pulsar la talla recomendada, el sistema deberá seleccionarla en el detalle (no la añade a la
  bolsa por sí solo).
- **AC-6** Cuando el cliente guarda sus medidas en el perfil, el sistema deberá validarlas (altura 120–220,
  busto, cintura y cadera 50–200 cm, enteros) y usarlas en las siguientes recomendaciones. Deberá poder
  borrarlas.
- **AC-7** Un visitante sin sesión no recibirá recomendación personal; verá la guía de tallas de la
  categoría si existe (el enlace del detalle deja de estar muerto).
- **AC-8** Una prenda de talla `Única` o con una sola talla no muestra recomendación.

### Administrador
- **AC-9** El administrador deberá poder crear, editar y borrar la guía de tallas por categoría: para cada
  talla, rangos mínimo y máximo de busto, cintura y cadera; los rangos de una misma medida no se solapan.
- **AC-10** El administrador deberá ver las prendas con cambios por talla: número de cambios, a qué lado
  (mayor o menor) y el calce resultante, ordenadas por número de cambios.
- **AC-11** Encargado, cajero y cliente no podrán gestionar la guía ni ver ese informe (403).

### Datos y privacidad
- **AC-12** Las medidas del cliente solo las ve y edita el propio cliente; nunca aparecen en respuestas
  para otros roles ni en la bitácora (solo «medidas actualizadas»).
- **AC-13** La recomendación y el calce usan solo datos de la empresa del portal (RLS); las medidas son del
  cliente y valen en cualquier tienda.

## Fuera de alcance
- Escanear el cuerpo con la cámara para medir.
- Convertir entre sistemas de talla sin guía, o entre marcas.
- Recomendar talla en la caja del personal.
- Modelos de ML (cuando haya volumen de cambios se puede proponer como mejora).

## Preguntas resueltas (usuario, 2026-12-14)
- **P1** Disponible en **todos los planes** (sin funcionalidad de plan nueva).
- **P2** Las medidas se piden **solo desde el perfil**.
- **P3** Calce marcado con **mínimo 3 cambios y dos tercios** hacia el mismo lado.

## Riesgos
- **Pocos datos al principio:** casi todo saldrá de medidas o de la talla preferida, con confianza baja o
  media. Es honesto y mejora con el uso; el informe AC-10 lo hace visible.
- **Datos corporales:** son personales. Mitigación: opcionales, borrables, solo del propio cliente, fuera de
  la bitácora (AC-12).
- **Migración sobre `clientes`**, tabla que el código desplegado ya escribe: columnas nuevas **nulas**, sin
  valor por defecto obligatorio (regla de `CLAUDE.md`).
