# Diseño · CU-I02 — Asesor de talla inteligente   Nivel: 3   Estado: aprobado (2026-12-14)

**Fase SDD:** 2 de 4. Requisitos aprobados en `spec.md` (2026-12-14).

---

## Hallazgos que condicionan el diseño

| ID | Hallazgo | Consecuencia |
| :--- | :--- | :--- |
| D1 | `VentaORM`/`VentaDetalleORM` viven en `comercial/cu28_ventas_reservas/modelos.py` (no en `catalogo`, como dice `CLAUDE.md`); los cambios, en `compras_pagos`. | El repositorio del asesor lee ventas y cambios con **SQL de solo lectura** (`text()` parametrizado) en vez de importar modelos de otros paquetes, como `cu05_empresas_supervision`. Se corrige `CLAUDE.md` al cerrar. |
| D2 | `ventas.id_cliente` es el id global del cliente; la RLS limita a la empresa del contexto. | El historial y el calce salen solo de la empresa del portal sin filtrar a mano (AC-13). |
| D3 | El perfil del cliente es `GET/PUT/PATCH /api/v1/perfil` (CU04, solo rol `cliente`) y `talla_preferida` es texto libre (`String(10)`). | Las medidas se añaden al mismo contrato (campos nuevos opcionales, compatibles) y un `DELETE /api/v1/perfil/medidas`. `talla_preferida` se compara sin mayúsculas contra `tallas.codigo`. |
| D4 | Las tallas se distinguen por su código: numéricas (`36`…`44`), `Única` y letras (`XS`…`XXL`); `tallas.orden` las ordena dentro de cada sistema. | `sistema(talla)` = `numerica` si el código son dígitos, `unica` si es «Única», si no `letras`. Subir o bajar una talla = la siguiente por `orden` **del mismo sistema y entre las variantes activas de la prenda**. |
| D5 | El detalle de prenda (CU07) ya lo consumen web y móvil. | No se toca su contrato: el asesor es un endpoint aparte que el detalle consulta. |

## Backend

### Migración `0024_asesor_talla` (`down_revision = "0023"`)

```sql
ALTER TABLE fashionstore.clientes
    ADD COLUMN altura_cm  SMALLINT,   -- nulas: el código desplegado sigue escribiendo clientes sin ellas
    ADD COLUMN busto_cm   SMALLINT,
    ADD COLUMN cintura_cm SMALLINT,
    ADD COLUMN cadera_cm  SMALLINT,
    ADD CONSTRAINT chk_clientes_altura  CHECK (altura_cm  IS NULL OR altura_cm  BETWEEN 120 AND 220),
    ADD CONSTRAINT chk_clientes_medidas CHECK (
        (busto_cm   IS NULL OR busto_cm   BETWEEN 50 AND 200) AND
        (cintura_cm IS NULL OR cintura_cm BETWEEN 50 AND 200) AND
        (cadera_cm  IS NULL OR cadera_cm  BETWEEN 50 AND 200));

CREATE TABLE fashionstore.guia_tallas (
    id_guia      BIGSERIAL PRIMARY KEY,
    id_tenant    BIGINT NOT NULL DEFAULT <contexto> REFERENCES fashionstore.tenants(id_tenant),
    id_categoria INTEGER NOT NULL,
    id_talla     INTEGER NOT NULL REFERENCES fashionstore.tallas(id_talla),   -- catálogo global
    busto_min SMALLINT, busto_max SMALLINT,
    cintura_min SMALLINT, cintura_max SMALLINT,
    cadera_min SMALLINT, cadera_max SMALLINT,
    CONSTRAINT uq_guia_tallas_tenant_pk UNIQUE (id_tenant, id_guia),
    CONSTRAINT uq_guia_tallas UNIQUE (id_tenant, id_categoria, id_talla),
    CONSTRAINT fk_guia_tallas_categoria FOREIGN KEY (id_tenant, id_categoria)
        REFERENCES fashionstore.categorias (id_tenant, id_categoria) ON DELETE CASCADE,
    CONSTRAINT chk_guia_tallas_rangos CHECK (   -- cada par completo o vacío, y min <= max
        (busto_min IS NULL) = (busto_max IS NULL) AND (busto_min IS NULL OR busto_min <= busto_max) AND ...),
    CONSTRAINT chk_guia_tallas_alguna CHECK (busto_min IS NOT NULL OR cintura_min IS NOT NULL OR cadera_min IS NOT NULL)
);
-- + RLS aislamiento_tenant y GRANT, como 0023
```

Sin funcionalidad de plan (P1). El `downgrade` borra la tabla y las columnas. La FK hacia `categorias`
necesita `uq_categorias_tenant_pk` (patrón de `0013`): se comprueba en T-01.

### Paquete `catalogo/cu_i02_asesor_talla/`

```
router.py, servicio.py, repositorio.py, esquemas.py
motor.py        # funciones puras: sistema, talla por medidas, por historial, por preferida, calce, ajuste
```

**Motor (`motor.py`, puro y determinista):**

1. **Candidatas** = tallas de las variantes activas de la prenda; si son menos de 2 o la única es `Única` → sin recomendación (AC-8).
2. **Fuente 1 · medidas + guía** de la categoría de la prenda (si no tiene, la de su categoría padre): para cada fila
   de la guía, cuántas medidas del cliente caen dentro de su rango. Gana la talla con más medidas dentro (al menos
   una); empate → la mayor («si dudas, la superior», como la guía actual de Buscar). Confianza **alta** con 2 o más
   medidas dentro, **media** con 1.
3. **Fuente 2 · historial**: tallas de las líneas de ventas `pagada` del cliente en la misma categoría, **sin** las
   líneas devueltas en un cambio y **con** las variantes nuevas de sus cambios. Gana la más frecuente (empate → la
   más reciente). Confianza **alta** con 3 o más compras, **media** con 1–2.
4. **Fuente 3 · talla preferida**: `clientes.talla_preferida` contra `tallas.codigo`. Confianza **baja**.
5. Cada fuente solo vale si su talla está entre las candidatas y en su sistema (A6, AC-4); si no, la siguiente.
6. **Calce de la prenda (A4)**: pares devuelta → nueva **de la misma prenda** dentro de un cambio, comparando el
   `orden` en el mismo sistema. Con 3 o más y dos tercios hacia mayor → «talla pequeño», se sube una talla; hacia
   menor → «talla grande», se baja. Si no hay talla siguiente entre las candidatas, se mantiene y se dice.
7. Salida: talla, confianza y motivos en texto (fuente y, si aplica, calce).

### Contratos

| Método y ruta | Auth | Entrada | Salida / errores |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/asesor-talla/productos/{id}` | opcional + `X-Tenant` | — | `{recomendacion: {id_talla, codigo, confianza: "alta"\|"media"\|"baja", motivos: [str]} \| null, sin_recomendacion: "SIN_SESION"\|"SIN_DATOS"\|"TALLA_UNICA"\|null, guia: {categoria, filas: [{id_talla, codigo, busto: [min,max]\|null, cintura, cadera}]} \| null, calce: "pequeno"\|"grande"\|null}` · 404 prenda |
| `GET /api/v1/perfil` / `PUT` / `PATCH` (CU04) | cliente | + `altura_cm, busto_cm, cintura_cm, cadera_cm` opcionales | perfil con las medidas · 422 fuera de rango |
| `DELETE /api/v1/perfil/medidas` (nuevo) | cliente | — | 204 |
| `GET /api/v1/asesor-talla/guias` | administrador | — | `[{id_categoria, categoria, filas: [...]}]` |
| `PUT /api/v1/asesor-talla/guias/{id_categoria}` | administrador | `{filas: [{id_talla, busto_min, busto_max, ...}]}` (reemplaza) | guía guardada · 422 rangos solapados o vacíos · 404 categoría |
| `DELETE /api/v1/asesor-talla/guias/{id_categoria}` | administrador | — | 204 |
| `GET /api/v1/asesor-talla/calce` | administrador | — | `[{id_producto, nombre, cambios, a_mayor, a_menor, calce}]` ordenado por `cambios` |

- **Visitante (AC-7):** `recomendacion = null`, `sin_recomendacion = "SIN_SESION"` y la guía si existe.
- **Empleado** con sesión en el portal: se trata como visitante (no es cliente; sin medidas ni historial).
- **Solapes (AC-9):** en el servicio, por cada medida, los rangos de distintas tallas de la misma guía no se tocan.
- **Bitácora (AC-12):** `MEDIDAS_ACTUALIZADAS` / `MEDIDAS_BORRADAS` sin valores; `GUIA_TALLAS_GUARDADA` con la categoría.
- La recomendación es de lectura y no escribe nada.

## Web

- `modules/catalogo/cu_i02_asesor_talla/`: servicio y componente `app-asesor-talla` en el detalle de prenda (CU07),
  junto al selector de talla: «Tu talla recomendada: **M** · confianza media», los motivos y, al pulsar, emite la
  talla para que el detalle la seleccione (AC-5). Sin datos, enlace al perfil para completar las medidas (AC-3).
- El enlace muerto «Guía de Tallas» del detalle abre la guía de la categoría (AC-7); sin guía, se oculta.
- Perfil del cliente: sección «Mis medidas» (formulario tipado, validación 120–220 / 50–200) y «Borrar mis medidas».
- Panel `/admin/asesor-talla` (`roleGuard` administrador; acceso desde el dashboard): editor de guía por categoría
  (tabla de tallas × medidas) e informe de calce.

## Móvil

- `modulos/catalogo/cu_i02_asesor_talla/`: datasource con `ClienteHttpApi()`, DTO con `fromJson`, BLoC sellado.
- Tarjeta del asesor en `PantallaProductoDetalle` (pulsar selecciona la talla) y hoja «Guía de tallas».
- Perfil: sección «Mis medidas» con guardar y borrar. Sin panel de administración (solo web).

## Pruebas

- **Unitarias del motor:** cada fuente, orden de prioridad, empates, sistemas distintos (AC-4), `Única` (AC-8), calce
  con umbral exacto (3 cambios, 2/3), ajuste en el extremo.
- **Servicio y HTTP:** visitante, sin datos, perfil (rangos, borrar, no expone medidas a otros), guía (solapes, 403
  por rol), calce.
- **Integración** (`test_multitenant.py`): una venta y un cambio de la empresa B no influyen en la recomendación ni en
  el calce de FASHION STORE; la guía de B no se ve en FASHION STORE; las medidas del cliente sirven en ambas.
- **Web y móvil:** payloads literales capturados del backend.

## Riesgos y mitigación

| Riesgo | Mitigación |
| :--- | :--- |
| Migración sobre `clientes`, que el código desplegado escribe. | Columnas nulas y CHECK que admiten nulo. |
| Pocos datos: casi todo saldrá de la talla preferida. | Confianza baja visible; el informe de calce muestra cuándo hay señal. |
| Datos corporales. | Opcionales, borrables, solo el propio cliente, sin valores en bitácora. |
| SQL directo sobre tablas de otros paquetes (D1). | Solo lectura, parametrizado, cubierto por la prueba de integración. |
