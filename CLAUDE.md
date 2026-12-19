# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

FashionStore es un e-commerce omnicanal de alta costura femenina. Monorepo con tres aplicaciones
que comparten una única base de datos PostgreSQL desplegada en Neon.

| Directorio | Stack | Rol |
| :--- | :--- | :--- |
| `Ec-backend/` | Python ≥ 3.11 · FastAPI · SQLAlchemy 2.0 · Alembic | API REST, única fuente de verdad de datos e importes |
| `Ec-frontend/` | Angular 21 · standalone · Signals · Tailwind | Cliente web |
| `Ec-mobile/` | Flutter 3.x · Dart 3 | Cliente móvil (rol Cliente) y caja del personal (P2-CU16/CU17), con reportes por voz de CU31 |

El idioma del dominio es el español: nombres de clase, variables, comentarios y documentación.

---

## Comandos

### Backend (`Ec-backend/`)

El entorno virtual vive en `.venv/`. En este repositorio se invoca por ruta directa:

```bash
./.venv/Scripts/python.exe -m pytest -q          # suite completa
./.venv/Scripts/python.exe -m pytest tests/modules/compras_pagos -q   # un paquete
./.venv/Scripts/python.exe -m pytest tests/modules/compras_pagos/test_cu15_checkout.py::test_tramitacion_exitosa_crea_venta_pendiente -v   # un test
./.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

`ruff` está declarado en el extra `dev` de `pyproject.toml` pero **no está instalado** en el
`.venv` actual; requiere `pip install -e ".[dev]"` antes de usarlo.

`pyproject.toml` fija `pythonpath = ["app", "."]`, de modo que los imports son `from core...` y
`from modules...` sin el prefijo `app.`.

### Frontend Web (`Ec-frontend/`)

```bash
npm start                      # ng serve con proxy a 127.0.0.1:8000
npx tsc -p tsconfig.app.json --noEmit
npx ng test --watch=false      # Vitest sobre el builder de Angular
npx ng test --watch=false --include="src/app/app.routes.spec.ts"   # un archivo
npx ng build
```

**No ejecutes `npx vitest` directamente**: no carga el `initTestEnvironment` de Angular y toda la
suite falla con «Need to call TestBed.initTestEnvironment() first». Usa siempre `ng test`.

### Mobile (`Ec-mobile/`)

```bash
dart analyze                                  # debe terminar en «No issues found!»
flutter test
flutter test test/shopping_bag_test.dart
flutter run --dart-define=API_URL=http://10.0.2.2:8000 --dart-define=WEB_URL=http://10.0.2.2:4200
```

Sin `--dart-define`, `api_config.dart` apunta en Android/iOS a **producción**: `API_URL` → Render y
`WEB_URL` → Vercel (origen de los recursos relativos `/ar/...` de `modelo_ar_url`). En escritorio y
web usa `localhost`.

CU10 (vestidor) en móvil: Motor 1 = `camera` + `google_mlkit_pose_detection` (iOS ≥ 15.5); Motor 2 =
WebView con `assets/vestidor/decart_vton.html`, que pide el token con `POST /vestidor/token?canal=movil`
(sin `allowedOrigins`: la página es `file://` y su `Origin` es `null`). Solo se prueba de verdad en
dispositivo físico.

---

## Metodología: Spec-Driven Development

El desarrollo se organiza por **caso de uso** (CU01, CU05, CU11…), no por capa técnica.

- `.agents/skills/fashionstore-{backend,frontend,mobile}-sdd/` — la «constitución» de cada stack:
  reglas de arquitectura, convenciones, listas de *Never* y *Ask First*, y los tokens de diseño.
  **Léelas antes de escribir código en un stack nuevo.**
- `.specs/changes/<id>/` — cambios en curso, con `spec.md`, `plan.md`, `tasks.md` y `checkpoint.md`
  (o un único `change-*.md` que agrupe las cuatro secciones).
- `.specs/finalized/<CU>/` — casos de uso terminados.
- `.specs/modules/<paquete>/<CU>-*.md` — especificación permanente tras la promoción.
- `.specs/architecture/directriz-navegacion-hub-and-spoke.md` — directriz de navegación, transversal
  y obligatoria en web y móvil.
- `CHANGELOG.md` — bitácora numerada de defectos corregidos. Al arreglar un bug real, añade su
  entrada con causa y solución.

**Colisión de numeración de CU.** En `SI2-Parcial1.md`, CU31 es «Registrar venta presencial» y
CU32 «Procesar venta presencial y emitir comprobante», mientras que CU34 es «Reportes» (con comandos de
voz) y CU35 «Exportar». En el código conviven los dos nombres:
- `cu31_cu32_punto_venta` (paquete `compras_pagos`, ruta web `/admin/pos`) es el POS de caja: CU31 + CU32
  del documento. Spec en `.specs/finalized/CU31-CU32-punto-de-venta-presencial/` y
  `.specs/modules/compras_pagos/CU31-CU32-punto-de-venta-presencial.md`. Solo web.
- `cu31_reportes_voz` (paquete `comercial`, `.specs/finalized/CU31/`) cubre CU34 + CU35 en web y móvil.
  Su spec permanente es `.specs/modules/comercial/CU31-reportes-voz.md`; los documentos de
  `finalized/CU31/` que excluyen el móvil están marcados como superados.

Cuando el usuario diga «CU31», aclara a cuál se refiere.

**CU de innovación (`CU-I01`…`CU-I06`).** Casos de uso propios del proyecto, fuera de los documentos de
los parciales: CU-I01 búsqueda visual por foto (hecho), CU-I02 asesor de talla (hecho), CU-I03 outfits (hecho),
CU-I04 reposición y transferencias (hecho, solo web), CU-I05 lista de deseos con alertas (hecho), CU-I06 salud de empresas SaaS (hecho, solo web). Al
no tener flujo en ningún documento, su `spec.md` lo define y la implementación es *Ask First*. Paquetes y
carpetas usan el prefijo `cu_i01_…`.

**Flujo de gate:** el usuario aprueba la especificación antes de que se escriba código, y aprueba
cada bloque (Backend → Web → Mobile) antes de pasar al siguiente. No cruces ese límite sin permiso
explícito.

---

## Reglas que esta base de código ya ha pagado caro

### La base de datos manda, no la migración inicial

`alembic/versions/0001_base_ddl.py` **por sí sola no describe el esquema desplegado**: recoge el DDL
inicial de la especificación y difiere del estado final en nombres de columna (`estado_activo`
frente a `activa`, `nit_rut` frente a `nit`), en tipos (`TIMESTAMPTZ` frente a `DATE`) y en las
tablas y columnas añadidas por `0002`–`0011`. Confiar en `0001` aisladamente ya tumbó catálogo,
búsqueda y colecciones en producción (defecto 34 del `CHANGELOG.md`).

Antes de mapear una tabla, **consulta el esquema real** (o `Ec-backend/specs/diseno_fisico_neon.sql`):

```bash
./.venv/Scripts/python.exe -c "
import os, sys; sys.path.insert(0,'app')
from dotenv import load_dotenv; load_dotenv()
from sqlalchemy import create_engine, text
with create_engine(os.environ['DATABASE_URL']).connect() as c:
    for r in c.execute(text('''SELECT column_name, data_type FROM information_schema.columns
        WHERE table_schema='fashionstore' AND table_name='ventas' ORDER BY ordinal_position''')):
        print(r)
"
```

Cuando el nombre real difiera del término de dominio, pásalo como primer argumento posicional y
conserva el atributo Python: `mapped_column("estado_activo", Boolean, ...)`.

`tests/test_esquema_bd.py` es la guardia permanente: compara `Base.metadata` contra
`information_schema` y falla ante columnas inexistentes, familias de tipo incompatibles o **valores
de enum del ORM que no existen en la base** (al enum `rol_usuario` del ORM le faltó
`super_administrador` y el super administrador no podía iniciar sesión). Se salta sola cuando no hay
`DATABASE_URL` en `Ec-backend/.env`.

Al comparar una columna enum declarada en una tabla ligera (`table(...)`, sin tipo) con un literal,
usa `CAST(col AS VARCHAR) = '...'`: psycopg 3 envía el literal como `VARCHAR` y PostgreSQL no compara
un enum con `varchar` (el panel del super administrador daba 500 por eso).

**La cadena de Alembic es lineal desde el defecto 45 del `CHANGELOG.md`:**
`0001 → … → 0008 → 0009 → 0009a → 0010 → 0010a → 0011`. `0009a` (CU28) y `0010a` (CU29) son
marcadores vacíos; los IDs llevan sufijo porque `0009` y `0010` ya pertenecían a migraciones con DDL
real. Desde la fundación multitenant la cadena sigue `0011 → 0012 → 0013 → 0014 → 0015 → 0016 → 0017
→ 0018 → 0019 → 0020 → 0021 → 0022 → 0023 → 0024 → 0025 → 0026` (`0017`–`0019`: superadmin, reportes IA y ML; `0020`:
operación sin conexión; `0021`: cambios de prenda, P2-CU18; `0022`: `dispositivos.token_push`, notificaciones push
RF37; `0023`: búsqueda visual, CU-I01; `0024`: medidas en `clientes` y `guia_tallas`, CU-I02; `0025`: `categorias.rol_outfit`, `looks` y `look_prendas`, CU-I03; `0026`: `lista_deseos` y tipos `deseo_*` de `avisos_cliente`, CU-I05). Comprueba con `alembic current` en qué revisión están producción y
`pruebas-multitenant` antes de asumirlo.
**Nueva migración:** `down_revision = "0026"` e ID nuevo y único (`0027`); comprueba `alembic heads` antes
de enviarla.
Una migración que añade una columna `NOT NULL` a una tabla que el código desplegado ya escribe necesita
un valor por defecto: entre la migración y el push sigue corriendo el código anterior.

**Las migraciones se aplican a mano, antes del push** (defecto 55): Render no ejecutó el
`preDeployCommand` de `render.yaml`, y desplegar código que espera un esquema nuevo sobre una base sin
migrar tumba producción. El orden es: ensayar en la rama de Neon `pruebas-multitenant`
(`alembic -x db=pruebas upgrade head`, con `upgrade → downgrade → upgrade`), crear la rama de respaldo
de producción (RNF18: `neonctl branches create --name respaldo-pre-NNNN`, o desde la consola), aplicar en producción
(`alembic upgrade head`, que usa `DATABASE_URL_MIGRACIONES`), comprobar `alembic current` y solo
entonces hacer push. Alembic se conecta como dueño de las tablas (`DATABASE_URL_MIGRACIONES`); la
aplicación, con `fashionstore_app`, que no puede hacer DDL.

La cadena `0001 → 0011` reproduce el esquema previo al Parcial 2 (las 31 tablas, 236
columnas, 10 enums, 46 índices, 3 vistas y el trigger); dos tablas de Neon aún no tienen modelo
ORM (`historial_navegacion` y `solicitudes_reporte_ia`; `sesiones_vestidor_virtual` e
`interacciones_chatbot` ya lo tienen, en CU10 y CU19), por lo que cualquier `--autogenerate` debe
revisarse antes de aplicarse.

### Multitenancy: toda fila de negocio pertenece a una empresa (Parcial 2, P2-CU13)

Spec permanente: `.specs/modules/plataforma/P2-CU13-CU12-fundacion-multitenant.md`.

- **Tabla `tenants`, columna `id_tenant`.** Las tablas de negocio llevan `id_tenant NOT NULL` con
  valor por defecto `NULLIF(current_setting('app.id_tenant', true), '')::bigint`: un `INSERT` que no la
  indique toma la empresa del contexto. En el ORM se mapea con `server_default=FetchedValue()`.
  Globales (sin `id_tenant`): `ciudades`, `tallas`, `colores`, `clientes`, `codigos_recuperacion`,
  `tenants`, `planes`, `funcionalidades`. `usuarios` la lleva solo para empleados (clientes y super
  administrador sin empresa; CHECK `chk_usuarios_tenant_segun_rol`).
- **Contexto por transacción.** `get_db` fija la empresa de la cabecera `X-Tenant`; **sin cabecera la
  sesión queda sin empresa** (no hay empresa por defecto desde P2-CU02). `get_current_user` aplica el
  token: la empresa de un **empleado** manda (otra cabecera → 403 `TENANT_NO_COINCIDE`); el **cliente**
  navega en la de la cabecera (su token no lleva empresa). Un listener `after_begin` (`core/tenant.py`)
  aplica `set_config(..., true)` al empezar **cada** transacción. Nunca uses `SET` de sesión: Neon usa
  PgBouncer en modo transacción.
- **Acceso (P2-CU02).** Login solo con correo y contraseña; el **correo es único en toda la plataforma**
  (`uq_usuarios_email`). Antes de conocer la empresa, la RLS de `usuarios` oculta a los empleados de
  otras empresas: para buscar una cuenta por correo usa `core.tenant.entrar_en_cuenta` /
  `localizar_cuenta` (función `cuenta_por_email`) o `autenticacion_seguridad.cuentas.correo_ocupado`,
  nunca un `SELECT` directo sobre `usuarios`. Las empresas visibles al público salen de
  `empresas_disponibles()` (activas y con suscripción vigente). Los códigos de empresa no pueden
  coincidir con rutas de la web (`chk_tenants_codigo_reservado`).
- **Bitácora sin empresa.** `registrar_evento_seguro` inserta sin `RETURNING` y en un punto de
  guardado: una fila con `id_tenant` nulo no es legible y un `RETURNING` sobre ella rompe la
  transacción (defecto 57). No vuelvas a insertar en `bitacora` con el ORM.
- **Row Level Security** en 31 tablas. Sin contexto no se ve ni se escribe nada. La app se conecta con
  `fashionstore_app` (NOBYPASSRLS); `neondb_owner` se salta la RLS y solo lo usan migraciones y scripts.
  El modo plataforma (`app.modo_plataforma = 'on'`) solo para el super administrador y la
  localización del webhook de Stripe.
- **Tabla nueva de negocio = `id_tenant` + `UNIQUE (id_tenant, pk)` + FK compuestas
  `(id_tenant, fk) → (id_tenant, pk)` hacia otras tablas de empresa + política `aislamiento_tenant`.**
  Una vista nueva necesita `security_invoker = true` o se salta la RLS.
- **Claves únicas por empresa** (SKU, comprobante, cupón, categoría, temporada…), no globales.
- **Clientes:** cuenta global, registrada por empresa en `cliente_tenant`. Carrito, reserva y venta
  apuntan a `cliente_tenant`; un cliente no registrado recibe 403 `CLIENTE_NO_REGISTRADO`.
- **La RLS de `usuarios` deja leer las cuentas sin empresa** (clientes y super administrador) a
  cualquier sesión. Listar o modificar usuarios exige filtrar en SQL por rol de empleado y `id_tenant`,
  como `_alcance` en `cu20_usuarios_roles`; si no, una empresa ve y toca cuentas ajenas (defecto 63).
- **Sucursales del empleado (RN07, P2-CU03):** encargado y cajero operan en sus sucursales autorizadas
  (`empleado_sucursal`); `usuarios.id_sucursal` es solo la principal. Comprueba el acceso con
  `SucursalesEmpleadoServicio.autoriza(usuario, id_sucursal)` (el administrador opera en todas), nunca
  comparando con `usuario.id_sucursal`.
- **Planes (P2-CU12):** `SuscripcionServicio.validar` y `requiere_funcionalidad(...)` antes de cada
  operación restringida; los límites se leen de `planes`, nunca de constantes. Al validar un recurso con
  límite se toma un `pg_advisory_xact_lock` por empresa y recurso: valida **antes** de insertar y
  confirma después, en la misma transacción. Para mostrar el uso, `SuscripcionServicio.uso(db, recurso)`.
- **Ciudades, tallas y colores son catálogos globales:** el administrador de una empresa solo los
  consulta; los gestiona el super administrador (P2-CU08).
- **Parámetros de la empresa (P2-CU11):** se leen con `ParametrosEmpresaServicio.vigentes(db)`, nunca
  con constantes. La operación que use uno guarda el valor que la rige al crearse (una reserva, su
  `vence_en`): cambiar la configuración no recalcula nada ya registrado (CU11 A3).
- **Las pruebas simuladas no ven la RLS.** Lo que toque aislamiento se prueba en
  `tests/integracion/test_multitenant.py`, contra la rama de pruebas con `DATABASE_URL_PRUEBAS_APP`.
- **Toda variable nueva del `.env` se declara en `core/config.py`**: `pydantic-settings` rechaza las
  desconocidas y el backend no arranca (defecto 53).

### Los tests verdes no prueban que el contrato funcione

Toda la suite del backend mockea la sesión de base de datos, y durante un tiempo los DTO de Flutter
se construían con sus constructores sin ejercitar `fromJson`. Resultado: las tres suites en verde
mientras CU12 devolvía 422 en cada intento desde el móvil.

- Los mocks de respuesta deben ser **payloads literales copiados del backend**, no objetos armados
  a mano sobre la interfaz del cliente (ver `Ec-mobile/test/mocks/mock_carrito_api.dart`).
- FastAPI serializa `Decimal` como cadena JSON. En Dart se parsea con tolerancia; en TypeScript los
  importes se tipan como `string` y no se convierten a `number`.
- Para cambios que tocan base de datos, verifica end-to-end contra Neon además de los tests.

### Navegación Hub-and-Spoke

Existen **exactamente cuatro pantallas raíz**: Inicio, Buscar, Catálogo y Perfil. Solo ellas
muestran la navegación principal y tienen prohibido el botón de retroceso.

- **Web:** el cliente navega dentro del portal de su tienda, `/{codigo}/...` (P2-CU02). Las raíces
  cuelgan de `MainLayoutComponent`, hijo de la ruta `:codigo`; las hojas (`bolsa`, `colecciones`,
  `productos/:id`…) son hijas de `:codigo` fuera del layout, con su propio `← Volver` vía
  `Location.back()`. `app.routes.spec.ts` guarda el orden: el directorio (`path: ''`, `pathMatch:
  'full'`) primero; todas las rutas fijas (`login`, `admin/...`, redirecciones antiguas) **antes** de
  `:codigo`, que captura cualquier primer segmento; dentro del portal, la landing antes del layout; y el
  comodín `**` al final.
- **Mobile:** el `BottomNavigationBar` de 4 ítems pertenece en exclusiva a `PantallaPrincipalHub`.
  Las hojas se abren con `Navigator.push`, llevan `leading: BackButton()` y no declaran barra de
  navegación. Un `bottomNavigationBar` con una **barra de acción** (total + botón principal) sí es
  admisible, como en `ShoppingBagScreen`.

### Cero datos inventados

Toda prenda, precio, boutique y existencia debe proceder de PostgreSQL. Está prohibido rellenar
huecos con literales o *fallbacks* ficticios: la interfaz llegó a ofrecer boutiques y stock que el
backend rechazaba después. Si la base no tiene datos, la pantalla muestra su estado vacío.

El catálogo de la empresa **FASHION STORE** (los datos actuales) es **exclusivamente femenino**: ni
prendas, ni modelos, ni imágenes de respaldo masculinas, y la marca se escribe siempre «FASHION STORE».
Desde el Parcial 2 la regla es **por empresa (tenant)**: la empresa de prueba **Menshopping** es de moda
masculina (`SI2-Parcial2.md`, RF15). Nunca mezcles el catálogo de una empresa con el de otra.

---

## Arquitectura

### Backend

Monolito modular por capas: `Router → Servicio → Repositorio → ORM`.

```
app/modules/<paquete_dominio>/<cuNN_slug>/{router,servicio,repositorio,esquemas}.py
app/modules/<paquete_dominio>/modelos.py      # ORM a nivel de paquete
app/core/{config,database,deps,errors,security,token_blacklist}.py
```

Paquetes actuales: `autenticacion_seguridad`, `catalogo`, `reservas`, `compras_pagos` (incluye el POS
`cu31_cu32_punto_venta` y el cambio de prenda `cu18_cambio_prenda`, P2-CU18), `comercial` (CU27–CU29 y `cu31_reportes_voz`), `gestion_operativa` (CU21–CU26)
`seguridad` (CU30 bitácora), `plataforma` (modelo SaaS: empresas, planes, suscripciones; P2-CU12) y
`sincronizacion` (operación sin conexión: dispositivos, catálogo local, sincronización, conflictos con
reembolso y avisos al cliente; P2-CU14, CU19 y CU20).
Las integraciones externas viven en `app/integrations/`: `stripe_service.py`, `gemini_service.py`,
`decart_service.py` (CU10) y `fcm_service.py` (push, RF37), todas con simulador/fallback determinista
cuando falta la clave (salvo la búsqueda visual, que sin clave no se ofrece: un parecido inventado sería un
dato inventado). `core/` añade a lo anterior `tenant.py`, `tiempo.py`, `moneda.py`, `email_service.py` y
`limite_frecuencia.py`.

**Notificaciones push (RF37, spec `.specs/changes/P2-cierre-sesion-respaldos-push/`).** Un servicio
avisa al cliente con `fcm_service.notificar_cliente(db, id_cliente, titulo, cuerpo, datos)`, importado
dentro de la función. Solo **encola** el envío en `db.info`: un listener `after_commit` lo despacha y
`after_rollback` lo descarta, así que nunca se avisa de algo que no se confirmó. El push es de mejor
esfuerzo: sin `FIREBASE_CREDENCIALES` (ruta o JSON de la cuenta de servicio) funciona en modo
simulador y un fallo de FCM no tumba la operación. Los tokens viven en `dispositivos.token_push`
(por empresa, bajo RLS); el móvil los registra con `POST /api/v1/sin-conexion/dispositivos/token-push`
y prueba con `.../dispositivos/probar-push`. Hoy notifican reserva (crear, cancelar, vencer), pago, asistente,
sincronización y avisos de conflictos.

**Límite de frecuencia (CU-I01).** `core/limite_frecuencia.LimiteFrecuencia` es una ventana deslizante
**en memoria**: vale mientras el backend corra en una sola instancia de Render. La IP del cliente sale de
la primera entrada de `X-Forwarded-For` (Render arranca sin `--proxy-headers` y la web llega por Vercel), que
se puede falsificar: acompaña siempre un límite por IP con uno por empresa. Los errores 429 y 502 son
`TooManyRequestsError` y `BadGatewayError` de `core/errors.py`.

**Búsqueda visual (CU-I01).** El índice (`atributos_visuales_producto`) lo llena el administrador desde
`/admin/busqueda-visual`; una prenda cuya `imagen_url` cambia sale de la búsqueda hasta reindexarse. Tras
desplegar en una empresa nueva del plan Profesional hay que indexar su catálogo.

**Asesor de talla (CU-I02).** Motor de reglas puro en `cu_i02_asesor_talla/motor.py` (medidas + guía → historial
sin cambios → talla preferida, y ajuste por calce). Lee ventas y cambios de otros paquetes con SQL de solo lectura.
Las medidas viven en `clientes` (global) y se editan por el perfil (CU04).

**Outfits (CU-I03).** Motor de afinidad puro en `cu_i03_outfits/motor.py` (compras conjuntas, colección y color; ordena
por afinidad media por par). Una tienda solo muestra looks cuando su administrador asigna el rol de sus categorías en
`/admin/outfits`. «Añadir el look» no tiene endpoint propio: web y móvil llaman a la bolsa (CU11) por cada prenda.

**Lista de deseos (CU-I05).** Motor puro en `cu_i05_lista_deseos/motor.py`. Las alertas no se enganchan a cada cambio de
stock o precio: las detecta la revisión horaria (`POST /lista-deseos/revisar-alertas`, `X-Tareas-Token`). Las promociones
de CU27 no cambian el precio del catálogo (solo se canjean con cupón): se avisan aparte, y solo si tienen cupón.

**Salud de empresas (CU-I06).** Motor puro en `plataforma/cu_i06_salud_empresas/motor.py`; se calcula al consultar, sin
tabla. El ingreso mensual es una estimación por `planes.precio_mensual`, no lo cobrado (no hay tabla de cobros de
suscripción). La pestaña web se refresca sola cada 60 s mientras está visible.

**Reposición (CU-I04).** Motor puro en `gestion_operativa/cu_i04_reposicion/motor.py`; agrega las temporadas de una prenda
por sucursal. Aprobar reutiliza `ServicioGestionInventario.transferir_mercaderia(..., respetar_minimo=True, confirmar=False)`
de CU24: una transferencia de stock nunca se escribe por otro camino.

**El dashboard del panel es `/admin`** (no `/admin/dashboard`, que solo redirige): un enlace a una ruta inexistente cae
en el comodín `**` y manda al directorio de tiendas.

**Probar en local contra la rama de pruebas:** `powershell -ExecutionPolicy Bypass -File scripts\levantar_pruebas.ps1`
(desde `Ec-backend`; `-Recarga` añade `--reload`). Arrancado con el `uvicorn` de siempre, el backend usa la
`DATABASE_URL` de `.env`, que es **producción**: con una migración aún no aplicada allí, falla (p. ej. el login tras
`0024`). Para el móvil, el APK de pruebas lleva la IP del PC (`--dart-define=API_URL=http://<IP>:8000`); si la IP
cambia, el botón de servidor del login permite cambiarla sin recompilar (solo hasta cerrar la app).

**Tareas programadas.** `.github/workflows/tareas-programadas.yml` llama cada hora a
`POST /api/v1/reservas/vencer-expiradas` con la cabecera `X-Tareas-Token` (`TAREAS_TOKEN`, secreto en
GitHub y en Render), que recorre las empresas disponibles y vence sus reservas expiradas.

- **Router:** solo HTTP. Sin lógica de negocio ni consultas ORM.
- **Servicio:** negocio y transacción; una unidad de trabajo por caso de uso. No importa `fastapi`;
  lanza excepciones de dominio de `core/errors.py`, que `main.py` traduce a códigos HTTP
  (`NotFoundError`→404, `ConflictError`→409, `AuthorizationError`→403, `DomainError`→400).
- El acceso entre paquetes va por el **servicio** del otro paquete, nunca por sus modelos.

Cuidado con dónde vive un modelo antes de declararlo: `VentaORM` y `VentaDetalleORM` están en
`modules/comercial/cu28_ventas_reservas/modelos.py`. Redeclararlos en otro paquete produce
`InvalidRequestError` por tabla duplicada; extiéndelos donde ya están y reexpórtalos.

**Inventario y dinero:**
- Todo importe es `Decimal`/`NUMERIC`. Nunca `float`.
- El servidor recalcula siempre subtotal, descuento y total; los importes que envíe el cliente se
  ignoran.
- Semántica fija: `subtotal` agrega precios de lista, `descuento` el ahorro, y siempre
  `total = subtotal − descuento`. El IVA de Bolivia (13 %, `core/moneda.py`) va incluido en el precio y
  solo se desglosa para mostrarlo; no se persiste.
- **Moneda y hora de Bolivia (fix de P2-CU11).** Cada empresa cobra en BOB o USD
  (`configuracion_tenant.moneda`; no cambia si ya tiene ventas). Los importes se muestran con
  `formatear_importe` (backend), el pipe `importe` (web) o `formatoImporte` (móvil); nunca con «€» ni
  con un símbolo escrito a mano, y Stripe cobra en esa moneda. «Hoy» y el inicio del día se calculan
  con `core/tiempo.py` (`America/La_Paz`), nunca con `date.today()` ni `datetime.now()`; PostgreSQL usa
  la misma zona en cada transacción.
- Toda variación de stock se escribe en `movimientos_inventario` dentro de la misma transacción,
  con `id_usuario_responsable`.
- La lectura de inventario previa a una escritura usa `SELECT … FOR UPDATE`. La clave única real de
  `inventario_sucursal` es `(id_variante, id_sucursal, id_temporada)`: filtrar solo por los dos
  primeros con `scalar_one_or_none()` provoca `MultipleResultsFound` en cuanto hay dos temporadas.
- `venta_detalle.subtotal_linea` es `GENERATED ALWAYS`: se mapea en solo lectura con
  `FetchedValue()`; incluirla en un `INSERT` hace que PostgreSQL rechace la sentencia.
- **Vencimiento de reservas (P2-CU15, RN25):** `reservas.vence_en = creado_en + horas_vencimiento_reserva`,
  fijado al crearla; una cita posterior responde 400 `CITA_FUERA_DE_PLAZO`. Web y móvil ofrecen las horas
  con `franjasDeCita`; nunca una fecha fija («mañana a las 11:30»).
- **Sincronización (P2-CU19):** reutiliza los servicios en línea mediante sus piezas sin `commit`
  (`ReservaServicio.registrar`, `PagoServicio.completar_venta_cobrada`…): un `commit` dentro de otro flujo
  confirmaría también lo ajeno. Una compra ya cobrada nunca se rechaza: se abre un conflicto (CU20).
- El trigger `trg_descontar_inventario` fue **neutralizado** en la migración `0009`. El movimiento
  de stock lo ejecuta el servicio, como en `ReservaServicio` y `CheckoutServicio`.

**Errores no controlados:** `capturar_errores_no_controlados` se registra *antes* que el
`CORSMiddleware` a propósito. `add_middleware` antepone, así que el primero declarado queda por
dentro y su 500 sí atraviesa CORS. Un `@app.exception_handler(Exception)` no sirve: Starlette lo
monta en el `ServerErrorMiddleware`, por fuera de CORS, y el navegador reporta «Failed to fetch»
en lugar del error real.

### Frontend Web

```
src/app/modules/<paquete_dominio>/<cuNN_slug>/{paginas,componentes,servicios,modelos}/
src/app/core/{guards,interceptors,layouts}/
```

- Componentes **standalone** con `ChangeDetectionStrategy.OnPush` explícito. `NgModule` prohibido.
- Estado con Signals (`signal`, `computed`); inyección con `inject()`, nunca por constructor.
- Control de flujo `@if`/`@for` con `track`. `*ngIf`/`*ngFor` prohibidos.
- Los servicios reemplazan su estado con la respuesta del servidor; no derivan importes en cliente.
- **Decart (CU10) depende de dos entradas de `angular.json` que no deben quitarse:** el asset que copia
  `frame-metadata-worker.js` de `@decartai/sdk` a la raíz de la salida y
  `serve.options.prebundle.exclude: ["@decartai/sdk"]`. Sin ellas el worker da 404, LiveKit no envía
  fotogramas y la sesión queda `connected` sin generar nunca (defecto 46). Tras actualizar el SDK,
  comprueba que el archivo sigue en esa ruta.
- `authInterceptor` adjunta el JWT y gestiona el 401. Las claves de sesión (`fashionstore_token`,
  `fashionstore_user`) pertenecen en exclusiva a `LoginService`: usa `establecerSesion()` en lugar
  de escribir en `localStorage` desde otro sitio.
- **Portal de tienda (P2-CU02).** `TenantService.tenantActual` lo fija `tenantGuard` al entrar en
  `/{codigo}` y se limpia al salir; `authInterceptor` envía `X-Tenant` solo dentro del portal (el panel
  `/admin` va con el token del empleado). **Un enlace del cliente nunca se escribe absoluto:** usa
  `[routerLink]="'/bolsa' | rutaPortal"` en plantillas y `this.portal.ruta(['/productos', id])` en
  navegaciones. La marca se muestra con `<app-marca-tienda />`, no con «FASHION STORE» escrito.
- **PWA sin conexión (P2-CU14):** el service worker (`ngsw-config.json`) solo se activa en el build de
  producción y **nunca cachea la API**; los datos sin conexión salen de IndexedDB (`core/sin-conexion`),
  separados por tienda y cliente. Para probarlo: `ng build` y servir `dist/`, no `ng serve`.
- **No inyectes `TenantService` ni nada que dependa del `Router` en un proveedor que el `Router`
  necesite (`TitleStrategy`, etc.):** la dependencia circular deja la web en blanco (NG0200, defecto 58).
  Usa el `Injector` de forma diferida. `app.config.spec.ts` arranca con la configuración real.
- **El cajero no comparte el panel corporativo** (decisión del usuario, CU31-CU32): su único espacio es
  `/admin/pos`. El login lo envía allí y `cajeroACajaGuard` lo devuelve desde `/admin` y desde las rutas
  del panel sin guard de rol. Una ruta nueva del panel debe llevar `roleGuard` o `cajeroACajaGuard`.

### Mobile

```
lib/src/modulos/<paquete_dominio>/<cuNN_slug>/{datos,dominio,presentacion}/
lib/src/{core,navegacion}/
```

- `datos/` DTO con `fromJson`/`toJson`, datasources y repositorios; `presentacion/` BLoCs basados en
  `ChangeNotifier` con estados sellados (`sealed class`).
- El JWT se propaga por constructor desde `PantallaPrincipalHub` hasta cada pantalla hoja. Olvidarlo
  produce 401 con el usuario autenticado.
- `SesionManager` es un singleton con stream broadcast: los datasources notifican el 401 y
  `main.dart` redirige al login mediante `navigatorKey` global, por encima del `Navigator`.
- **Tienda elegida (P2-CU02).** El cliente la elige en `PantallaSeleccionEmpresa` (entre el login y el
  hub) y la cambia desde Perfil; el empleado usa la de su cuenta. Vive en `EmpresaActual` (`core/`).
  **Todo datasource nuevo usa `ClienteHttpApi()` como cliente por defecto**, nunca `http.Client()`: es
  el que añade `X-Tenant`; sin él el backend no devuelve datos de ninguna empresa. La marca visible es
  `EmpresaActual.instancia.marca`.
- **Personal en el móvil (P2-CU16/CU17):** `destinoTrasLogin` (en `main.dart`) envía a administrador,
  encargado y cajero a `PantallaCaja`, su espacio, sin el hub del cliente; el super administrador sigue
  en el hub. Una pantalla nueva de empleado se abre desde la caja, nunca desde el hub, y reutiliza su
  `CajaBloc` (sucursal, red, `api`), como `PantallaCambioPrenda` (P2-CU18).
- **Sin conexión (P2-CU14/CU19):** SQLite (`core/sin_conexion/almacen_local.dart`) y
  `SinConexionServicio.instancia`, que crea el hub solo para clientes; en el resto del código usa
  `instanciaSiExiste`. Las pruebas usan `sqflite_common_ffi` con `inMemoryDatabasePath`. La sesión
  (token, usuario y tienda) se guarda en la base local: mientras el token no vence, la app entra
  directa al hub o a la caja, con o sin conexión; un 401 o el cierre de sesión la borran sin tocar
  las operaciones pendientes.
- **Push (RF37):** `ServicioPush.instancia` (`core/push/servicio_push.dart`, `firebase_messaging`) se
  inicializa en `main.dart`; el cliente activa o desactiva los avisos desde Perfil, y pulsar una
  notificación navega a su pantalla (reservas, asistente, sincronización). Android solo aplica el
  plugin de Google Services si existe `android/app/google-services.json`, que **no se versiona**: sin
  él la app compila y el push queda inactivo.
- `RenderFlex overflowed` ha reaparecido siete veces. Usa `Expanded`/`Flexible` con
  `overflow: TextOverflow.ellipsis` en lugar de reducir tamaños de fuente; para un precio, que no debe
  truncarse, un `Wrap`.

---

## CI y PR

- **Nada entra a `main` sin PR.** `.github/workflows/ci.yml` corre en cada PR y en cada push a `main`
  seis checks, todos obligatorios junto con el de Vercel:
  - `backend` (`pytest` sin integración);
  - `migraciones` (una sola cabeza, toda la cadena en un PostgreSQL temporal, `downgrade -1` +
    `upgrade` y `test_esquema_bd`);
  - `integracion` (contra `pruebas-multitenant` con el secreto `DATABASE_URL_PRUEBAS_APP`; falla si
    falta);
  - `web` (`tsc`, `ng test`, `ng build`) y `movil` (`dart analyze --fatal-infos`, `flutter test`);
  - `guardas` (`.github/scripts/guardas.sh` y gitleaks). Los falsos positivos de gitleaks van en
    `.gitleaksignore` con la huella que imprime gitleaks (hoy, la clave **publicable** `pk_test_` de
    Stripe en `environment.prod.ts`; la secreta `sk_` solo vive en Render y en `Ec-backend/.env`).
- **Las guardas** rechazan hashes y contraseñas escritos en el código o en migraciones, archivos `.env`
  versionados, «€» o `'EUR'` en web y móvil, `date.today()`/`datetime.now()` fuera de
  `core/tiempo.py` y `cleanUrls`. Se ejecutan en local con `bash .github/scripts/guardas.sh`.
- **Revisión:** `.github/CODEOWNERS` asigna cada ruta a su responsable (`reparticion.md`); el PR
  necesita la aprobación del otro miembro. Migraciones, `core/`, despliegue, CI y reglas del proyecto
  las aprueba Gustavo.
- **El CI no toca producción ni aplica migraciones.** La que traiga un PR se aplica a mano en
  producción antes de fusionarlo (casilla de la plantilla del PR).
- Un usuario inicial (super administrador, empresa de prueba…) nunca se crea con una contraseña fija en
  una migración: lo crea un script que la pide sin mostrarla.

## Despliegue

- **Backend:** Render (`render.yaml`, `rootDir: Ec-backend`). Espera arranques en frío; la conexión
  usa `pool_pre_ping`. `DATABASE_URL` usa el rol `fashionstore_app`; `DATABASE_URL_MIGRACIONES`, el
  dueño. Render **no** aplica las migraciones: hazlo a mano antes del push (ver la cadena de Alembic).
  El despliegue automático espera a que pasen los checks del CI (*Auto-Deploy: After CI Checks Pass*).
- **Web:** Vercel (`https://fashionstorefront.vercel.app`). `vercel.json` reescribe `/api/:path*` al
  backend de Render y todo lo demás a `index.html` — de ahí que la ruta comodín de Angular sea
  imprescindible. **No actives `cleanUrls`:** rompe esa reescritura y toda ruta distinta de `/` da 404 al
  abrirla o recargarla (defecto 59).
- **Base de datos:** Neon PostgreSQL, esquema `fashionstore`. `Ec-backend/.env` no está versionado.
  Ramas: la principal (producción), `pruebas-multitenant` (ensayo de migraciones y pruebas de
  integración) y `respaldo-pre-NNNN` (copia previa a cada migración; la primera, `respaldo-pre-0012`).
- **Respaldos (RNF18):** el automático es `.github/workflows/respaldo.yml` (diario 03:00 de Bolivia,
  `pg_dump` cifrado con gpg en Cloudflare R2, retención de 30 días en el bucket); el manual, la pestaña
  «Respaldos» del panel del super administrador (`GET /api/v1/plataforma/respaldos`, datos con `COPY`,
  de toda la plataforma o de una empresa). Se restaura **solo en una rama nueva de Neon**: el automático
  con la acción «restaurar» del mismo flujo; el manual con `scripts/restaurar_respaldo.py`
  (`DATABASE_URL_RESTAURACION`, tras `alembic upgrade <revisión de la cabecera>`). Ambos rechazan el
  endpoint de producción. Ningún respaldo se guarda en el repo ni en el disco del servidor.
