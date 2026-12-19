"""CU-I05 · Lista de deseos con alertas.

Spec: `.specs/changes/CU-I05-lista-deseos/plan.md` § Datos.

- `lista_deseos`: prendas que un cliente guarda en una tienda, con la talla deseada (opcional), el precio al añadirla y
  el último precio y estado de stock vistos por la revisión periódica. Tabla de empresa: `id_tenant` con el valor por
  defecto del contexto, `UNIQUE (id_tenant, pk)`, FK compuestas a `cliente_tenant` y `productos` y política
  `aislamiento_tenant`. Nadie la escribe hasta el push: sin ventana de riesgo.
- `avisos_cliente.tipo`: el CHECK admite `deseo_stock` y `deseo_precio` (ampliación compatible con el código desplegado).

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-18
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0026"
down_revision: Union[str, None] = "0025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

S = "fashionstore"
ROL_APP = "fashionstore_app"
TENANT = "NULLIF(current_setting('app.id_tenant', true), '')::bigint"
PLATAFORMA = "(current_setting('app.modo_plataforma', true) = 'on')"
TIPOS_ANTES = ("reserva_cancelada", "reembolso_aceptado", "reembolso_procesado")
TIPOS_DESPUES = TIPOS_ANTES + ("deseo_stock", "deseo_precio", "deseo_promocion")


def _check_avisos(tipos: tuple) -> None:
    valores = ", ".join(f"'{t}'" for t in tipos)
    op.execute(f"""
        DO $$
        DECLARE nombre text;
        BEGIN
            FOR nombre IN SELECT conname FROM pg_constraint
                WHERE conrelid = '{S}.avisos_cliente'::regclass AND contype = 'c'
                  AND pg_get_constraintdef(oid) LIKE '%tipo%'
            LOOP
                EXECUTE format('ALTER TABLE {S}.avisos_cliente DROP CONSTRAINT %I', nombre);
            END LOOP;
        END $$;
    """)
    op.execute(f"ALTER TABLE {S}.avisos_cliente ADD CONSTRAINT chk_avisos_cliente_tipo CHECK (tipo IN ({valores}))")


def upgrade() -> None:
    op.execute(f"""
        CREATE TABLE {S}.lista_deseos (
            id_deseo          BIGSERIAL PRIMARY KEY,
            id_tenant         BIGINT        NOT NULL DEFAULT {TENANT}
                              CONSTRAINT fk_lista_deseos_tenant REFERENCES {S}.tenants(id_tenant),
            id_cliente        BIGINT        NOT NULL,
            id_producto       BIGINT        NOT NULL,
            id_talla          INTEGER       CONSTRAINT fk_lista_deseos_talla REFERENCES {S}.tallas(id_talla),
            alertas           BOOLEAN       NOT NULL DEFAULT true,
            precio_referencia NUMERIC(12,2) NOT NULL CHECK (precio_referencia >= 0),
            precio_observado  NUMERIC(12,2) NOT NULL CHECK (precio_observado >= 0),
            con_stock         BOOLEAN       NOT NULL,
            promociones_avisadas INTEGER[]  NOT NULL DEFAULT '{{}}',
            creado_en         TIMESTAMPTZ   NOT NULL DEFAULT now(),
            CONSTRAINT uq_lista_deseos_tenant_pk UNIQUE (id_tenant, id_deseo),
            CONSTRAINT uq_lista_deseos_cliente_producto UNIQUE (id_tenant, id_cliente, id_producto),
            CONSTRAINT fk_lista_deseos_cliente FOREIGN KEY (id_tenant, id_cliente)
                REFERENCES {S}.cliente_tenant (id_tenant, id_cliente) ON DELETE CASCADE,
            CONSTRAINT fk_lista_deseos_producto FOREIGN KEY (id_tenant, id_producto)
                REFERENCES {S}.productos (id_tenant, id_producto) ON DELETE CASCADE
        )
    """)
    op.execute(f"CREATE INDEX ix_lista_deseos_producto ON {S}.lista_deseos (id_tenant, id_producto)")

    estandar = f"id_tenant = {TENANT} OR {PLATAFORMA}"
    op.execute(f"ALTER TABLE {S}.lista_deseos ENABLE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY aislamiento_tenant ON {S}.lista_deseos USING ({estandar}) WITH CHECK ({estandar})")
    op.execute(f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROL_APP}') THEN
                GRANT SELECT, INSERT, UPDATE, DELETE ON {S}.lista_deseos TO {ROL_APP};
                GRANT USAGE, SELECT, UPDATE ON SEQUENCE {S}.lista_deseos_id_deseo_seq TO {ROL_APP};
            END IF;
        END $$;
    """)

    _check_avisos(TIPOS_DESPUES)


def downgrade() -> None:
    op.execute(f"DELETE FROM {S}.avisos_cliente WHERE tipo IN ('deseo_stock', 'deseo_precio', 'deseo_promocion')")
    _check_avisos(TIPOS_ANTES)
    op.execute(f"DROP TABLE IF EXISTS {S}.lista_deseos")
