# Especificación Técnica Permanente: Armado de outfits «Completa el look» — CU-I03

**Fuente:** CU de innovación elegido por el usuario (2026-12-14); no figura en los documentos de los parciales.
Decisiones: P1 sin llamada a una IA por visita · P2 «Añadir el look a la bolsa» con la talla del asesor (CU-I02)
preseleccionada y editable · P3 todos los planes.
**Paquete de Dominio:** `catalogo`.
**Backend:** `app/modules/catalogo/cu_i03_outfits/` (`motor.py` puro, `repositorio.py`, `servicio.py`, `router.py`) ·
`rol_outfit` en `CategoriaORM`, `LookORM` y `LookPrendaORM` en `catalogo/modelos.py` · migración `0025_outfits`.
**Frontend:** `src/app/modules/catalogo/cu_i03_outfits/` (`completa-el-look` en el detalle de prenda; panel
`/admin/outfits`).
**Mobile:** `lib/src/modulos/catalogo/cu_i03_outfits/` (`SeccionCompletaElLook` y `HojaAnadirLook` en
`PantallaProductoDetalle`).
**Estado:** 🟢 Aprobado y verificado (2026-12-18), incluida la prueba manual en web y teléfono.
**Historial del cambio:** `.specs/finalized/CU-I03-outfits/`.

---

## 1. Reglas

| ID | Regla |
| :--- | :--- |
| O1 | Cada categoría tiene un rol (`superior`, `inferior`, `completa`, `abrigo`, `accesorio`) que asigna el administrador; una subcategoría sin rol hereda el del padre; sin rol no entra en looks. |
| O2 | Un look contiene la prenda vista y es `superior + inferior` o `completa`, más opcionalmente `abrigo` y `accesorio`. |
| O3 | Afinidad entre dos prendas: +10 por venta pagada en que coinciden (tope 40), +15 misma colección, +10 si el color coincide o alguno es neutro (solo con atributos visuales de CU-I01). Los looks se ordenan por la **afinidad media por par**; los motivos se muestran en orden fijo. |
| O4 | Solo prendas activas y con stock en alguna sucursal activa. Un rol por look; como máximo una prenda estampada (cuando se sabe). |
| O5 | Sin llamada a una IA por visita. |
| O6 | Los looks curados activos cuyas prendas siguen disponibles salen primero; cuentan en el máximo de 3. |
| O7 | Añadir el look: una llamada a la bolsa (CU11) por prenda, con la variante elegida; la talla del asesor viene preseleccionada (solo clientes); una prenda que falla no detiene las demás. |
| O8 | Todos los planes. |

## 2. Contratos (`/api/v1/outfits`)

| Método y ruta | Auth | Salida / errores |
| :--- | :--- | :--- |
| `GET /productos/{id}` | opcional + `X-Tenant` | `{looks: [{id_look, curado, nombre, motivos[], total, moneda, prendas: [{id_producto, nombre, precio, imagen_url, rol, variantes: [{id_variante, id_talla, talla, color, disponible}], id_talla_recomendada}]}]}` · 404 |
| `GET /admin/categorias` | administrador | `[{id_categoria, nombre, id_categoria_padre, rol_outfit, rol_efectivo}]` |
| `PUT /admin/categorias/{id}/rol` | administrador | `{rol_outfit}` · 422 · 404 |
| `GET /admin/looks` · `POST /admin/looks` · `PUT /admin/looks/{id}` · `DELETE /admin/looks/{id}` | administrador | `{nombre, activo, ids_producto: [2–4]}` · 422 `LOOK_INVALIDO` · 409 `LOOK_NOMBRE_DUPLICADO` · 404 |

## 3. Datos (`0025`)

`categorias.rol_outfit VARCHAR(10)` nula con CHECK. `looks` (`nombre` único por empresa, `activo`) y `look_prendas`
(FK compuestas a `looks` y `productos`, `ON DELETE CASCADE`); ambas con RLS `aislamiento_tenant`.

## 4. Verificación

Backend: `test_cu_i03_motor.py` (25), `test_cu_i03_outfits.py` (41) e integración en `test_multitenant.py` (compras y
looks de otra empresa no cruzan; guardado real de un look). Web y móvil con payloads literales de `pruebas-multitenant`.

## 5. Pendiente conocido

- Sin roles asignados una tienda no muestra looks: tras desplegar, asignarlos en `/admin/outfits`.
- No hay calzado en los catálogos actuales; `accesorio` cubre complementos si se crean.
