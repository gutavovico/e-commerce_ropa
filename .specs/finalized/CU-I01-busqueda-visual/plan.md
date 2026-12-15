# Diseño · CU-I01 — Búsqueda visual por foto   Nivel: 3   Estado: aprobado (2026-12-14)

**Fase SDD:** 2 de 4. Requisitos aprobados en `spec.md` (2026-12-14).

---

## Hallazgos que condicionan el diseño

| ID | Hallazgo | Consecuencia |
| :--- | :--- | :--- |
| D1 | `requiere_funcionalidad` **no valida nada si no hay usuario** (deja el 401 al endpoint). | Como los visitantes pueden buscar (P2), el servicio llama además a `SuscripcionServicio.validar(db, funcionalidad="busqueda_visual")`, que funciona con la empresa de la cabecera `X-Tenant`. |
| D2 | No hay ningún límite de frecuencia en el backend (tampoco en CU19). | Se crea `core/limite_frecuencia.py` (ventana deslizante en memoria). Válido con **una** instancia en Render; con varias haría falta un almacén compartido. |
| D3 | `productos` ya tiene `uq_productos_tenant_pk (id_tenant, id_producto)` (`0013`). | La tabla nueva usa FK compuesta hacia ella, según la regla multitenant. |
| D4 | `GeminiService` llama a la API REST con `urllib` y timeouts de 5–6 s, solo con texto. | Método nuevo con imagen en línea (`inline_data`), salida JSON con esquema y timeout de 15 s (AC-6). Sin dependencias nuevas. |
| D5 | Las `imagen_url` sembradas apuntan a Unsplash (`https`). | El servidor descarga la imagen para indexarla: necesita protección SSRF (ver Riesgos). |

## Backend

### Paquete `catalogo/cu_i01_busqueda_visual/`

```
router.py        # HTTP: multipart, auth opcional/obligatoria, límites
servicio.py      # BusquedaVisualServicio: buscar, estado; IndiceVisualServicio: indexar, listar, corregir
repositorio.py   # consultas sobre atributos_visuales_producto y productos
esquemas.py      # Pydantic
vocabulario.py   # listas cerradas y pesos de la puntuación
puntuacion.py    # función pura: (atributos_foto, atributos_prenda) -> (puntos, coincidencias)
descarga.py      # descarga segura de imagen_url para indexar
```

`IndiceVisualServicio` vive aquí y no en `gestion_operativa`: no hace falta engancharse a CU22 (ver
AC-12 abajo), así que no hay acceso cruzado entre paquetes.

### Vocabulario cerrado (`vocabulario.py`)

| Atributo | Valores | Peso |
| :--- | :--- | ---: |
| `tipo_prenda` | vestido, blusa, camisa, camiseta, top, falda, pantalon, jean, short, chaqueta, abrigo, saco, sueter, enterizo, conjunto, otro | 30 |
| `color_dominante` | negro, blanco, beige, gris, marron, rojo, rosa, naranja, amarillo, verde, azul, celeste, morado, dorado, plateado, multicolor | 25 |
| `estampado` | liso, floral, rayas, cuadros, lunares, animal, geometrico, abstracto, otro | 15 |
| `largo` | corto, medio, midi, largo, no_aplica | 10 |
| `silueta` | ajustada, recta, holgada, evase, oversize | 8 |
| `manga` | sin_manga, tirantes, corta, tres_cuartos, larga, globo | 5 |
| `escote` | redondo, v, cuadrado, barco, halter, cuello_camisa, alto, no_aplica | 4 |
| `tejido` | algodon, denim, seda_satin, punto, lino, cuero, encaje, gasa, otro | 3 |
| `colores_secundarios` | lista de colores (hasta 3) | — |

**Puntuación** (`puntuacion.py`, función pura y determinista): suma de pesos de los atributos iguales.
`color_dominante` vale la mitad (12) si el dominante de uno está entre los secundarios del otro. Si el
`tipo_prenda` difiere, la puntuación se **limita a 39**, por debajo del mínimo de 40 (AC-4): una falda
roja nunca aparece como un vestido rojo. Un atributo nulo en cualquiera de los dos lados no suma ni
resta. Empate → orden por `id_producto`, para resultados estables.

### Gemini (`integrations/gemini_service.py`)

`extraer_atributos_visuales(imagen: bytes, mime: str) -> dict | None`: `generateContent` con la imagen
en `inline_data`, `responseMimeType: application/json` y un `responseSchema` con los enums del
vocabulario y `es_prenda: boolean`. Timeout 15 s, intenta el modelo principal y luego el de respaldo,
como el resto del servicio. Devuelve `None` sin clave (`IA_API_KEY`). La salida se **revalida** contra el
vocabulario: un valor fuera de lista se trata como nulo. La imagen nunca se registra en los logs (V3).

### Migración `0023_busqueda_visual` (`down_revision = "0022"`)

```sql
CREATE TABLE fashionstore.atributos_visuales_producto (
    id_atributos        BIGSERIAL PRIMARY KEY,
    id_tenant           BIGINT NOT NULL DEFAULT NULLIF(current_setting('app.id_tenant', true), '')::bigint
                        REFERENCES fashionstore.tenants(id_tenant),
    id_producto         BIGINT NOT NULL,
    tipo_prenda         VARCHAR(30),
    color_dominante     VARCHAR(30),
    colores_secundarios VARCHAR(30)[] NOT NULL DEFAULT '{}',
    estampado           VARCHAR(30),
    largo               VARCHAR(30),
    silueta             VARCHAR(30),
    manga               VARCHAR(30),
    escote              VARCHAR(30),
    tejido              VARCHAR(30),
    imagen_url_indexada VARCHAR(500),          -- imagen de la que salieron los atributos
    origen              VARCHAR(10) NOT NULL,  -- 'ia' | 'manual'
    estado              VARCHAR(10) NOT NULL,  -- 'indexado' | 'fallido'
    motivo_fallo        VARCHAR(200),
    actualizado_en      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_atributos_visuales_producto_tenant_pk UNIQUE (id_tenant, id_atributos),
    CONSTRAINT uq_atributos_visuales_producto UNIQUE (id_tenant, id_producto),
    CONSTRAINT fk_atributos_visuales_producto FOREIGN KEY (id_tenant, id_producto)
        REFERENCES fashionstore.productos (id_tenant, id_producto) ON DELETE CASCADE,
    CONSTRAINT chk_atributos_visuales_origen CHECK (origen IN ('ia', 'manual')),
    CONSTRAINT chk_atributos_visuales_estado CHECK (estado IN ('indexado', 'fallido'))
);
-- + RLS habilitada y forzada, política aislamiento_tenant, GRANT a fashionstore_app (como en 0021)
INSERT INTO fashionstore.funcionalidades (codigo, nombre) VALUES ('busqueda_visual', 'Búsqueda visual por foto');
INSERT INTO fashionstore.plan_funcionalidades (id_plan, codigo_funcionalidad)
SELECT id_plan, 'busqueda_visual' FROM fashionstore.planes WHERE nombre = 'Profesional';   -- P1
```

El `downgrade` borra la tabla, las filas de `plan_funcionalidades` y la funcionalidad. No toca tablas
existentes: el código desplegado sigue funcionando entre la migración y el push.
`busqueda_visual` se añade a `FUNCIONALIDADES` en `cu12_validar_suscripcion/servicio.py`.

**AC-12 sin tocar CU22:** una prenda entra en la búsqueda solo si
`atributos.estado = 'indexado' AND atributos.imagen_url_indexada = productos.imagen_url`. Si CU22 cambia la
imagen, deja de coincidir y la prenda queda pendiente sola. Una corrección **manual** (`origen = 'manual'`)
fija `imagen_url_indexada` a la imagen vigente y la indexación automática la salta mientras la imagen no
cambie (AC-13).

### Contratos (`/api/v1/busqueda-visual`)

| Método y ruta | Auth | Entrada | Salida / errores |
| :--- | :--- | :--- | :--- |
| `GET /estado` | opcional, `X-Tenant` | — | `{disponible: bool, motivo: "SIN_IA" \| "PLAN" \| null}`. La interfaz muestra el botón solo si `disponible`. |
| `POST /` | opcional, `X-Tenant` | multipart: `foto` (archivo), `canal` (`web` \| `movil`) | 200 `{atributos_reconocidos: {...}, resultados: [{id_producto, nombre, precio, moneda, imagen_url, puntuacion, coincidencias: ["color", ...], disponible, sucursales: [{id_sucursal, nombre, cantidad}]}]}` · 422 `IMAGEN_NO_VALIDA` / `PRENDA_NO_RECONOCIDA` · 403 plan · 429 `DEMASIADAS_BUSQUEDAS` · 502 `IA_NO_DISPONIBLE` · 503 `BUSQUEDA_VISUAL_NO_DISPONIBLE` |
| `GET /indice?estado=pendiente\|indexado\|fallido` | administrador | — | `[{id_producto, nombre, imagen_url, estado, origen, atributos, motivo_fallo}]` |
| `POST /indice` | administrador | — | `{indexadas, fallidas: [{id_producto, motivo}], pendientes_restantes}` |
| `PUT /indice/{id_producto}` | administrador | atributos del vocabulario | fila actualizada con `origen: "manual"` · 422 valor fuera de vocabulario |

- **Lotes de indexación:** `POST /indice` procesa **10 prendas por llamada** (unos 15 s por prenda en el
  peor caso; Render corta las peticiones largas). La web repite la llamada mientras
  `pendientes_restantes > 0`, mostrando el progreso.
- **Precio y moneda:** `precio_base` como cadena `Decimal` y la moneda de la empresa (P2-CU11); el
  cliente lo formatea con `importe` / `formatoImporte`.
- **Sucursales:** se reutiliza `DisponibilidadServicio.consultar_disponibilidad` (CU09), en el mismo
  paquete.
- **Límite (AC-10):** clave `usuario:<id>` o `ip:<primera de X-Forwarded-For>`, 10 por minuto, comprobado
  **antes** de leer el archivo y de llamar a Gemini.
- **Bitácora (AC-9):** `registrar_evento_seguro(accion="BUSQUEDA_VISUAL", ...)` con canal y número de
  resultados; sin imagen ni atributos.

### Orden de comprobaciones en `POST /`

límite → empresa en contexto → `validar(busqueda_visual)` → clave de IA (503) → tipo y tamaño del
archivo (422, sin llamar a Gemini; AC-5) → Gemini (502) → `es_prenda` (422) → puntuar prendas
indexadas de la empresa → disponibilidad de las 12 primeras → bitácora → respuesta.

Puntuar en Python es suficiente: se leen solo las columnas de atributos de las prendas indexadas de una
empresa (cientos de filas). Si el catálogo crece a decenas de miles, se pasa la puntuación a SQL sin
cambiar el contrato.

## Web (`Ec-frontend`)

- `modules/catalogo/cu_i01_busqueda_visual/`: servicio (`estado`, `buscar` con `FormData`, `indice`) y
  componente `boton-busqueda-visual` dentro de `buscar-productos` (raíz Buscar; sin cambios de rutas). Al
  elegir o arrastrar la foto muestra los atributos reconocidos como chips y las tarjetas de resultado,
  con enlace al detalle mediante `rutaPortal`. Con la lista vacía, rellena la búsqueda por texto con los
  atributos (AC-4).
- Panel: `/admin/busqueda-visual` con `roleGuard` (administrador): tabla por estado, botón «Indexar
  pendientes» con barra de progreso y edición de atributos con desplegables del vocabulario.

## Móvil (`Ec-mobile`)

- `modulos/catalogo/cu_i01_busqueda_visual/{datos,dominio,presentacion}`: datasource con
  `ClienteHttpApi()` (multipart), DTO con `fromJson` probado con payloads copiados del backend, BLoC con
  estados sellados.
- **Dependencia nueva `image_picker`** (*Ask First*): cámara o galería con compresión a ≤ 1600 px y
  calidad 85, para quedar muy por debajo de 5 MB. Botón en la pantalla Buscar; los resultados abren el
  detalle con `Navigator.push`.
- Solo cliente; la indexación es solo web.

## Pruebas

- **Unitarias:** `puntuacion.py` (tabla de casos, límite 39 por tipo distinto, colores secundarios,
  nulos); validación del vocabulario; servicio con Gemini simulado (AC-1 a AC-7, AC-9, AC-11 a AC-14);
  límite de frecuencia con reloj inyectado (AC-10); `descarga.py` rechaza IP privadas, esquemas no https y
  archivos > 5 MB.
- **Integración** (`test_multitenant.py`): una prenda indexada en la empresa B no aparece al buscar en
  FASHION STORE (AC-8), y la empresa en plan Básico recibe 403 también como visitante (D1).
- **Esquema:** `test_esquema_bd` con el ORM nuevo.
- **Web y móvil:** servicio y componente/BLoC con payloads literales del backend.
- **Manual:** indexar FASHION STORE y Menshopping en `pruebas-multitenant` y buscar con fotos reales en
  web y en un teléfono físico.

## Riesgos y mitigación

| Riesgo | Mitigación |
| :--- | :--- |
| **SSRF:** el servidor descarga `imagen_url`, que escribe el administrador. | `descarga.py`: solo `https`, resuelve el host y rechaza IP privadas, de loopback y link-local, sin seguir redirecciones a otro host, timeout de 10 s, máximo 5 MB y `Content-Type` de imagen. |
| Petición larga al indexar. | Lotes de 10 por llamada. |
| Gemini devuelve atributos inventados o fuera de lista. | `responseSchema` con enums y revalidación en servidor; corrección manual. |
| Costo por abuso. | Plan Profesional, 10 por minuto por cliente o IP. |
| Límite en memoria con varias instancias. | Hoy hay una; anotado en `CLAUDE.md` al cerrar. |

## Preguntas resueltas (usuario, 2026-12-14)

- **Q1** Se añade `image_picker` al móvil.
- **Q2** Pesos y mínimo de 40 aceptados; se ajustan tras probar con fotos reales sin cambiar el contrato.
