# Diseño · CU-I03 — Armado de outfits («Completa el look»)   Nivel: 3   Estado: aprobado (2026-12-18)

**Fase SDD:** 2 de 4. Requisitos aprobados en `spec.md` (2026-12-18).

---

## Hallazgos que condicionan el diseño

| ID | Hallazgo | Consecuencia |
| :--- | :--- | :--- |
| D1 | `categorias` es tabla de empresa ya escrita por CU23; tiene `id_categoria_padre`. | El rol va en una columna nueva **nula** `rol_outfit`; la herencia del padre se resuelve en el servicio. |
| D2 | `productos.id_coleccion` existe (nulable). | «Misma colección» es una señal barata y real. |
| D3 | El stock por prenda y sucursal ya se calcula en `cu_i01_busqueda_visual/repositorio.stock_por_sucursal` (mismo paquete). | Se reutiliza para filtrar prendas con stock (O4). |
| D4 | El asesor (CU-I02, mismo paquete) da la talla recomendada por prenda. | La respuesta del look incluye, por prenda, sus variantes con stock y la talla recomendada; el cliente no hace N llamadas extra. |
| D5 | Ventas y variantes viven en otros paquetes (`comercial`, `catalogo`). | Las compras conjuntas se leen con SQL de solo lectura, como en CU-I02. |

## Backend

### Migración `0025_outfits` (`down_revision = "0024"`)

```sql
ALTER TABLE fashionstore.categorias ADD COLUMN rol_outfit VARCHAR(10)          -- nula (D1)
    CONSTRAINT chk_categorias_rol_outfit CHECK (rol_outfit IS NULL OR
        rol_outfit IN ('superior','inferior','completa','abrigo','accesorio'));

CREATE TABLE fashionstore.looks (
    id_look BIGSERIAL PRIMARY KEY,
    id_tenant BIGINT NOT NULL DEFAULT <contexto> REFERENCES fashionstore.tenants,
    nombre VARCHAR(120) NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT true,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_looks_tenant_pk UNIQUE (id_tenant, id_look),
    CONSTRAINT uq_looks_nombre UNIQUE (id_tenant, nombre));

CREATE TABLE fashionstore.look_prendas (
    id_look_prenda BIGSERIAL PRIMARY KEY,
    id_tenant BIGINT NOT NULL DEFAULT <contexto>,
    id_look BIGINT NOT NULL, id_producto BIGINT NOT NULL,
    CONSTRAINT uq_look_prendas_tenant_pk UNIQUE (id_tenant, id_look_prenda),
    CONSTRAINT uq_look_prendas UNIQUE (id_tenant, id_look, id_producto),
    FOREIGN KEY (id_tenant, id_look) REFERENCES fashionstore.looks (id_tenant, id_look) ON DELETE CASCADE,
    FOREIGN KEY (id_tenant, id_producto) REFERENCES fashionstore.productos (id_tenant, id_producto) ON DELETE CASCADE);
-- + RLS aislamiento_tenant y GRANT en ambas
```

### Paquete `catalogo/cu_i03_outfits/`

`motor.py` (puro), `repositorio.py`, `servicio.py`, `router.py`, `esquemas.py`.

**Motor (`motor.py`):**

1. **Candidatas:** prendas activas, con stock (D3) y con rol (propio o heredado del padre), excluida la vista.
2. **Compatibilidad `afinidad(a, b)`** (entera, explicable):
   - comprados juntos: +10 por venta en que coinciden, hasta +40 → motivo «Otros clientes las compraron juntas»;
   - misma colección: +15 → «De la misma colección»;
   - armonía de color (solo si ambas tienen atributos visuales de CU-I01): mismo color o alguno neutro
     (negro, blanco, beige, gris) +10 → «Colores que combinan».
3. **Plantillas (O2):** si la vista es `superior` → mejor `inferior`; si `inferior` → mejor `superior`; si `completa`
   → sin pareja; si `abrigo`/`accesorio` → mejor `superior + inferior` o mejor `completa`. Después, opcionalmente,
   el mejor `abrigo` y el mejor `accesorio` que no sean la vista.
4. **Reglas duras (AC-3):** un rol por look; como máximo una prenda con estampado distinto de `liso` (si se sabe).
5. **Generación:** se arman los mejores looks por suma de afinidades entre la vista y cada prenda añadida (y entre sí),
   variando la pareja principal para no repetir prendas; hasta 3, sin duplicados. Una pareja con afinidad 0 sí puede
   entrar (no hay señal en contra), pero solo si no hay otra con afinidad > 0. Empates → `id_producto` menor.
6. **Look curado (O6):** si la vista está en un look curado activo cuyas prendas siguen activas y con stock, va primero
   («Propuesto por la tienda»); cuenta en el máximo de 3.

### Contratos (`/api/v1/outfits`)

| Método y ruta | Auth | Salida / errores |
| :--- | :--- | :--- |
| `GET /productos/{id}` | opcional + `X-Tenant` | `{looks: [{id_look \| null, curado: bool, nombre \| null, motivos: [str], total, moneda, prendas: [{id_producto, nombre, precio, imagen_url, rol, variantes: [{id_variante, talla, id_talla, color, disponible}], id_talla_recomendada \| null}]}]}` · 404 prenda. `total` = suma de `precio_base` (Decimal); la bolsa recalcula los importes reales. |
| `GET /admin/categorias` | administrador | `[{id_categoria, nombre, id_categoria_padre, rol_outfit, rol_efectivo}]` |
| `PUT /admin/categorias/{id}/rol` | administrador | `{rol_outfit: str \| null}` · 422 rol inválido · 404 |
| `GET /admin/looks` | administrador | `[{id_look, nombre, activo, prendas: [{id_producto, nombre, rol}]}]` |
| `POST /admin/looks`, `PUT /admin/looks/{id}` | administrador | `{nombre, activo, ids_producto: [2–4]}` · 422 `LOOK_INVALIDO` (no cumple O2, prendas sin rol o inactivas) · 409 nombre repetido |
| `DELETE /admin/looks/{id}` | administrador | 204 |

- La talla recomendada solo se calcula para un **cliente** (como CU-I02); visitante y empleado → `null`.
- «Añadir el look a la bolsa» **no** tiene endpoint propio: web y móvil llaman a `POST /api/v1/carrito/items` (CU11)
  por cada prenda con la variante elegida y la sucursal habitual, y reúnen los resultados (O7).
- Bitácora: `LOOK_GUARDADO`, `LOOK_BORRADO`, `ROL_CATEGORIA_CAMBIADO` (con ids, sin más datos).

## Web

- `modules/catalogo/cu_i03_outfits/`: servicio y componente `app-completa-el-look` en el detalle (CU07), bajo la
  ficha: tarjetas de look con las prendas (enlace al detalle con `rutaPortal`), total con el pipe `importe`, motivos y
  «Propuesto por la tienda». Botón «Añadir el look a la bolsa» → panel con talla y color por prenda (talla
  preseleccionada; solo variantes disponibles) → añade con el servicio de la bolsa existente e informa del resultado.
  Visitante → «Inicia sesión para añadirlo».
- Panel `/admin/outfits` (`roleGuard` administrador; acceso desde el dashboard): tabla de categorías con su rol
  (desplegable) y gestor de looks curados (nombre, activo, elegir 2–4 prendas).

## Móvil

- `modulos/catalogo/cu_i03_outfits/`: datasource con `ClienteHttpApi()`, DTO con `fromJson`, BLoC sellado.
- Sección «Completa el look» en `PantallaProductoDetalle` (tarjetas horizontales) y hoja «Añadir el look» con
  selectores por prenda, usando el datasource de la bolsa existente (CU11). Sin panel de administración.

## Pruebas

- **Motor:** plantillas por rol, herencia del padre, un rol por look, un estampado, sin stock fuera, orden por afinidad,
  curado primero, máximo 3 y sin duplicados.
- **Servicio y HTTP:** visitante y cliente (talla recomendada), admin (roles, looks válidos e inválidos, 403 por rol).
- **Integración:** compras conjuntas y looks de la empresa B no aparecen en FASHION STORE.
- **Web y móvil:** payloads literales; añadir el look con éxito parcial (una prenda sin stock en esa talla).

## Riesgos y mitigación

| Riesgo | Mitigación |
| :--- | :--- |
| Sin roles asignados no hay looks. | El panel lo dice; la guía de prueba incluye asignarlos. |
| Catálogo pequeño → pocos looks. | La sección se oculta (AC-4) antes que mostrar algo incoherente. |
| Añadir varias prendas puede fallar a medias. | Se informa qué se añadió y qué no; nada se deshace en silencio. |
| Migración sobre `categorias`. | Columna nula. |
