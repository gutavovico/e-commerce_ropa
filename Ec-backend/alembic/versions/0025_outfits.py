"""CU-I03 · Armado de outfits («Completa el look»).

Spec: `.specs/changes/CU-I03-outfits/plan.md` § Migración.

- `categorias.rol_outfit`: rol de la categoría en un look (superior, inferior, completa, abrigo, accesorio). Columna
  **nula**: el código desplegado (CU23) sigue escribiendo `categorias` sin ella entre la migración y el push.
- `looks` y `look_prendas`: looks curados por el administrador. Tablas de empresa: `id_tenant` con el valor por
  defecto del contexto, `UNIQUE (id_tenant, pk)`, FK compuestas y política `aislamiento_tenant`.

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-18
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0025"
down_revision: Union[str, None] = "0024"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

S = "fashionstore"
ROL_APP = "fashionstore_app"
TENANT = "NULLIF(current_setting('app.id_tenant', true), '')::bigint"
PLATAFORMA = "(current_setting('app.modo_plataforma', true) = 'on')"
TABLAS = {
    "looks": "looks_id_look_seq",
    "look_prendas": "look_prendas_id_look_prenda_seq",
}


def upgrade() -> None:
    op.execute(f"""
        ALTER TABLE {S}.categorias
            ADD COLUMN rol_outfit VARCHAR(10),
            ADD CONSTRAINT chk_categorias_rol_outfit CHECK (
                rol_outfit IS NULL OR rol_outfit IN ('superior', 'inferior', 'completa', 'abrigo', 'accesorio'))
    """)

    op.execute(f"""
        CREATE TABLE {S}.looks (
            id_look     BIGSERIAL PRIMARY KEY,
            id_tenant   BIGINT       NOT NULL DEFAULT {TENANT}
                        CONSTRAINT fk_looks_tenant REFERENCES {S}.tenants(id_tenant),
            nombre      VARCHAR(120) NOT NULL,
            activo      BOOLEAN      NOT NULL DEFAULT true,
            creado_en   TIMESTAMPTZ  NOT NULL DEFAULT now(),
            CONSTRAINT uq_looks_tenant_pk UNIQUE (id_tenant, id_look),
            CONSTRAINT uq_looks_nombre UNIQUE (id_tenant, nombre)
        )
    """)
    op.execute(f"""
        CREATE TABLE {S}.look_prendas (
            id_look_prenda BIGSERIAL PRIMARY KEY,
            id_tenant      BIGINT NOT NULL DEFAULT {TENANT}
                           CONSTRAINT fk_look_prendas_tenant REFERENCES {S}.tenants(id_tenant),
            id_look        BIGINT NOT NULL,
            id_producto    BIGINT NOT NULL,
            CONSTRAINT uq_look_prendas_tenant_pk UNIQUE (id_tenant, id_look_prenda),
            CONSTRAINT uq_look_prendas UNIQUE (id_tenant, id_look, id_producto),
            CONSTRAINT fk_look_prendas_look FOREIGN KEY (id_tenant, id_look)
                REFERENCES {S}.looks (id_tenant, id_look) ON DELETE CASCADE,
            CONSTRAINT fk_look_prendas_producto FOREIGN KEY (id_tenant, id_producto)
                REFERENCES {S}.productos (id_tenant, id_producto) ON DELETE CASCADE
        )
    """)

    estandar = f"id_tenant = {TENANT} OR {PLATAFORMA}"
    for tabla in TABLAS:
        op.execute(f"ALTER TABLE {S}.{tabla} ENABLE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY aislamiento_tenant ON {S}.{tabla} USING ({estandar}) WITH CHECK ({estandar})")
    tablas = ", ".join(f"{S}.{t}" for t in TABLAS)
    secuencias = ", ".join(f"{S}.{s}" for s in TABLAS.values())
    op.execute(f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROL_APP}') THEN
                GRANT SELECT, INSERT, UPDATE, DELETE ON {tablas} TO {ROL_APP};
                GRANT USAGE, SELECT, UPDATE ON SEQUENCE {secuencias} TO {ROL_APP};
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.execute(f"DROP TABLE IF EXISTS {S}.look_prendas")
    op.execute(f"DROP TABLE IF EXISTS {S}.looks")
    op.execute(f"""
        ALTER TABLE {S}.categorias
            DROP CONSTRAINT IF EXISTS chk_categorias_rol_outfit,
            DROP COLUMN IF EXISTS rol_outfit
    """)
