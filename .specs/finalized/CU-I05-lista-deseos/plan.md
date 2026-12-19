# Diseño · CU-I05 — Lista de deseos con alertas   Nivel: 3   Estado: aprobado (2026-12-18)

**Fase SDD:** 2 de 4. Requisitos aprobados en `spec.md` (2026-12-18). Migración `0026`.

---

## Hallazgos que condicionan el diseño

| ID | Hallazgo | Consecuencia |
| :--- | :--- | :--- |
| D1 | `cliente_tenant` tiene PK `(id_tenant, id_cliente)`. `TenantServicio.exigir_cliente_en_tenant` da 403 `CLIENTE_NO_REGISTRADO`. | La lista apunta a `cliente_tenant` con FK compuesta; el servicio exige el registro como el carrito. |
| D2 | `avisos_cliente.tipo` tiene un CHECK con 3 valores y `TIPOS_AVISO` los repite en el ORM. `AvisosServicio.crear` deja el aviso **y** encola el push (sale solo tras el `commit`). | `0026` amplía el CHECK con `deseo_stock` y `deseo_precio`; `TIPOS_AVISO` igual. La alerta se crea con `AvisosServicio.crear` (otro paquete, por su servicio). |
| D3 | El precio vigente es `precio_base` menos la promoción activa de mayor porcentaje (`ProductoDetalleRepositorio.obtener_promocion_activa`, CU07, con la fecha de Bolivia). | Una función `precio_vigente(db, producto)` reutiliza ese repositorio, para que la lista y el detalle nunca discrepen. |
| D4 | La tarea horaria llama a `POST /reservas/vencer-expiradas` con `X-Tareas-Token` y recorre `empresas_disponibles` con `fijar_contexto`. | Endpoint hermano `POST /lista-deseos/revisar-alertas`, mismo patrón; el workflow añade una llamada. |
| D5 | Los favoritos web/móvil viven en memoria (`CatalogoService.favoritos`, `CatalogoBloc._favoritos`, bloc del detalle). | Se sustituyen por un servicio de lista de deseos que carga los ids del servidor y alterna con la API; el resto de la pantalla no cambia. |

## Datos (`0026_lista_deseos`, `down_revision = "0025"`)

```
lista_deseos (
  id_deseo          BIGSERIAL PK,
  id_tenant         BIGINT NOT NULL DEFAULT <contexto> → tenants,
  id_cliente        BIGINT NOT NULL,
  id_producto       BIGINT NOT NULL,
  id_talla          INTEGER NULL → tallas (catálogo global),
  alertas           BOOLEAN NOT NULL DEFAULT true,
  precio_referencia NUMERIC(12,2) NOT NULL,   -- precio vigente al añadir (R2)
  precio_observado  NUMERIC(12,2) NOT NULL,   -- último precio visto por la revisión
  con_stock         BOOLEAN NOT NULL,         -- último estado de stock visto
  creado_en         TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (id_tenant, id_deseo), UNIQUE (id_tenant, id_cliente, id_producto),
  FK (id_tenant, id_cliente)  → cliente_tenant ON DELETE CASCADE,
  FK (id_tenant, id_producto) → productos (id_tenant, id_producto) ON DELETE CASCADE
)
```
RLS `aislamiento_tenant`, GRANT a `fashionstore_app`. `avisos_cliente`: CHECK con los 5 tipos. Downgrade: borra los
avisos de los tipos nuevos, restaura el CHECK y elimina la tabla.

## Backend · `catalogo/cu_i05_lista_deseos/`

`motor.py` (puro), `repositorio.py`, `servicio.py`, `router.py`, `esquemas.py`; `ListaDeseoORM` en
`catalogo/modelos.py`.

**Motor (por elemento, en cada revisión):**
- `stock_ahora` = alguna sucursal activa tiene ≥ 1 disponible de la talla deseada (o de cualquier variante activa si no
  hay talla).
- **Stock (R3/AC-4):** si `alertas` y `not con_stock and stock_ahora` → alerta `deseo_stock`. Siempre
  `con_stock ← stock_ahora` (vuelve a avisar solo tras agotarse otra vez).
- **Precio (R4/AC-5):** si `alertas` y `precio_ahora < precio_observado` → alerta `deseo_precio` con «antes / ahora».
  Siempre `precio_observado ← precio_ahora` (una subida no avisa, pero una bajada posterior sí).
- Al añadir: `precio_referencia = precio_observado = precio vigente`, `con_stock = stock actual` (no se avisa de lo que
  ya es cierto).
- Prenda inactiva: no avisa; sale de la lista visible.

**Contratos (`/api/v1/lista-deseos`, cliente con `X-Tenant`):**

| Método y ruta | Entrada | Salida / errores |
| :--- | :--- | :--- |
| `GET /` | — | `{alertas_activas, items: [{id_producto, nombre, imagen_url, id_talla, talla, precio_referencia, precio_actual, moneda, con_stock, alertas, creado_en}]}` |
| `GET /ids` | — | `[id_producto]` (para marcar corazones) |
| `PUT /{id_producto}` | `{id_talla?}` | el elemento (crea o cambia la talla) · 404 prenda · 422 talla inexistente en la prenda · 403 `CLIENTE_NO_REGISTRADO` |
| `DELETE /{id_producto}` | — | 204 (idempotente) |
| `PATCH /{id_producto}/alertas` | `{alertas}` | el elemento |
| `PATCH /alertas` | `{alertas}` | `{alertas_activas}` (todas, AC-6) |
| `POST /revisar-alertas` | `X-Tareas-Token` | `{empresas, revisados, avisos_stock, avisos_precio}` · 401 sin token |

`alertas_activas` = alguna fila con `alertas`; sin filas, `true`. Importes como cadena (Decimal). Visitante: 401;
empleado: 403. La revisión confirma por empresa (un fallo en una no deshace las demás) y es idempotente por el estado
guardado (AC-9).

## Adenda R9 · alerta de promoción (2026-12-19)
- `0026` (aún no aplicada en producción) añade `lista_deseos.promociones_avisadas INTEGER[] NOT NULL DEFAULT '{}'` y el
  tipo `deseo_promocion` al CHECK de `avisos_cliente` (y a `TIPOS_AVISO`).
- Repositorio: `promociones_con_cupon(db)` (SQL de solo lectura sobre `promociones`: activa, `now()` entre inicio y fin,
  cupón no vacío, usos disponibles) y `categorias_padre(db)` (`id_categoria → id_categoria_padre`).
- Motor puro: `promociones_aplicables(promos, id_producto, id_categoria, padres)` y `promociones_nuevas(aplicables,
  avisadas)`.
- `revisar_empresa`: con alertas activas, un aviso `deseo_promocion` por promoción nueva y se anota en
  `promociones_avisadas`; con alertas desactivadas no se anota (si se reactivan y sigue vigente, se avisa).

## Web
- `modules/catalogo/cu_i05_lista_deseos/`: `ListaDeseosService` (ids en un signal, `alternar`, lista, alertas).
- `CatalogoService.favoritos` pasa a leer de `ListaDeseosService`; corazón en catálogo, búsqueda y detalle llama a la
  API (visitante → login). En el detalle, se guarda la talla seleccionada si la hay.
- Perfil: la tarjeta «Wishlist» muestra el número real y enlaza a «Mi lista de deseos» (`/{codigo}/lista-deseos`, hoja
  con `← Volver`): prendas, precio actual vs referencia, stock de la talla, interruptor de alertas por prenda y global,
  quitar. Estado vacío.

## Móvil
- `lib/src/modulos/catalogo/cu_i05_lista_deseos/`: DTO con `fromJson`, datasource con `ClienteHttpApi()`, repositorio
  y `ListaDeseosBloc` (singleton por sesión, ids).
- Corazón en catálogo, búsqueda y detalle con la API; `PantallaListaDeseos` (hoja con `BackButton`) desde Perfil.
- La pulsación del push de `deseo_*` abre la bandeja de avisos (ya existe).

## Pruebas
- **Motor:** transición sin stock → con stock avisa una vez; con stock → sin → con avisa de nuevo; bajada avisa,
  subida no, subida y bajada avisa; sin `alertas` no avisa pero actualiza el estado; talla concreta vs cualquiera.
- **Servicio/HTTP:** añadir (precio y stock iniciales), quitar idempotente, talla ajena 422, 403 cliente no registrado
  y empleado, 401 visitante, alertas por prenda y global, revisión con y sin token.
- **Integración:** lista y avisos aislados por empresa (AC-8); revisión real que crea un aviso al reponer stock y otro
  al aplicar una promoción, y no duplica en la segunda pasada (AC-9); esquema (`test_esquema_bd`).
- **Web y móvil:** payloads literales de `pruebas-multitenant`; corazón persistente y pantalla de la lista.

## Riesgos y mitigación
| Riesgo | Mitigación |
| :--- | :--- |
| Migración con código antiguo corriendo. | Tabla nueva (nadie la escribe) y CHECK ampliado (compatible): sin ventana de riesgo. |
| Tocar el corazón en varias pantallas. | Solo cambia la fuente de los ids; pruebas existentes de catálogo/detalle en verde. |
| Revisión pesada con muchas listas. | Precios y stock por prenda distinta (no por fila); suficiente para miles de filas. |
