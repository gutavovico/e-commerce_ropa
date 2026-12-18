# Especificación Técnica Permanente: Asesor de talla inteligente — CU-I02

**Fuente:** CU de innovación elegido por el usuario (2026-12-14); no figura en los documentos de los parciales.
Decisiones: P1 todos los planes · P2 las medidas se piden solo desde el perfil · P3 calce con 3 cambios y dos
tercios hacia un lado.
**Paquete de Dominio:** `catalogo` (las medidas, en el perfil de `autenticacion_seguridad`, CU04).
**Backend:** `app/modules/catalogo/cu_i02_asesor_talla/` (`motor.py` puro, `repositorio.py`, `servicio.py`,
`router.py`) · `GuiaTallaORM` en `catalogo/modelos.py` · medidas en `ClienteORM` y CU04 · migración `0024_asesor_talla`.
**Frontend:** `src/app/modules/catalogo/cu_i02_asesor_talla/` (`asesor-talla` en el detalle de prenda,
`mis-medidas` en el perfil, panel `/admin/asesor-talla`).
**Mobile:** `lib/src/modulos/catalogo/cu_i02_asesor_talla/` (`TarjetaAsesorTalla` en `PantallaProductoDetalle`,
`PantallaMisMedidas` desde Perfil).
**Estado:** 🟢 Aprobado y verificado (2026-12-18), incluida la prueba manual en web y teléfono.
**Historial del cambio:** `.specs/finalized/CU-I02-asesor-talla/`.

---

## 1. Reglas

| ID | Regla |
| :--- | :--- |
| A1 | Reglas explicables, no ML. Fuentes en orden: (1) medidas del cliente + guía de la categoría (o de su categoría padre); (2) tallas compradas y **no cambiadas** en la categoría, más las recibidas en cambios; (3) `talla_preferida`. Cada recomendación dice de dónde sale. |
| A2 | Confianza en niveles, nunca porcentaje: medidas alta (≥2 medidas dentro) o media (1); historial alta (≥3 compras) o media; preferida baja. |
| A3 | Medidas opcionales (altura 120–220, contornos 50–200 cm, enteros) en `clientes` (global): valen en todas las tiendas. Solo las ve y edita el propio cliente; la bitácora registra el evento sin valores. |
| A4 | Calce: pares devuelta → nueva de la **misma prenda** en un cambio (P2-CU18), del mismo sistema. Con ≥3 y dos tercios hacia mayor, «talla pequeño» (se sube una talla); hacia menor, «talla grande». El ajuste no cambia la confianza. |
| A5 | Guía por empresa y categoría; rangos que no se solapan por medida. |
| A6 | Solo se recomienda una talla activa de la prenda y de su sistema (letras, números; `Única` y prendas de una sola talla no se recomiendan). Si una fuente no sirve, pasa a la siguiente. Empate en medidas → la mayor; en historial → la más reciente. |
| A7 | Todos los planes. Visitante y empleado reciben la guía pero no recomendación personal. |

## 2. Contratos

| Método y ruta | Auth | Salida / errores |
| :--- | :--- | :--- |
| `GET /api/v1/asesor-talla/productos/{id}` | opcional + `X-Tenant` | `{recomendacion: {id_talla, codigo, confianza, motivos[]} \| null, sin_recomendacion: "SIN_SESION"\|"SIN_DATOS"\|"TALLA_UNICA"\|null, guia: {id_categoria, categoria, filas: [{id_talla, codigo, busto, cintura, cadera}]} \| null, calce: "pequeno"\|"grande"\|null}` · 404 |
| `GET/PUT/PATCH /api/v1/perfil` (CU04) | cliente | + `altura_cm, busto_cm, cintura_cm, cadera_cm` · 422 fuera de rango |
| `DELETE /api/v1/perfil/medidas` | cliente | 204 |
| `GET /api/v1/asesor-talla/guias` | administrador | guías de la empresa |
| `PUT /api/v1/asesor-talla/guias/{id_categoria}` | administrador | reemplaza la guía · 422 solape, talla repetida o inexistente · 404 categoría |
| `DELETE /api/v1/asesor-talla/guias/{id_categoria}` | administrador | 204 · 404 sin guía |
| `GET /api/v1/asesor-talla/calce` | administrador | `[{id_producto, nombre, cambios, a_mayor, a_menor, calce}]` |

## 3. Datos (`0024`)

`clientes`: `altura_cm`, `busto_cm`, `cintura_cm`, `cadera_cm` (`SMALLINT` nulas, con CHECK de rango).
`guia_tallas`: `id_tenant`, `id_categoria` (FK compuesta), `id_talla` (catálogo global), pares mín/máx por medida
(completos o vacíos, 50–200, al menos uno); `UNIQUE (id_tenant, id_categoria, id_talla)`; RLS `aislamiento_tenant`.

## 4. Verificación

Backend: `test_cu_i02_motor.py` (26 casos), `test_cu_i02_asesor_talla.py`, `test_cu_i02_medidas_perfil.py` e
integración en `test_multitenant.py` (venta, cambio y guía de otra empresa no cruzan; medidas globales). Web y móvil
con payloads literales de `pruebas-multitenant`.

## 5. Pendiente conocido

- Con pocos cambios de prenda el calce casi nunca se activa; el informe del administrador lo muestra.
- La pantalla de perfil del móvil conserva datos de demostración inventados (perfil «Ana Valenzuela», dirección,
  tarjeta y personal shopper fijos): fuera de este CU, pendiente de decisión del usuario.
