"""CU-I02 · Asesor de talla inteligente.

Spec: `.specs/changes/CU-I02-asesor-talla/plan.md` § Migración.

- `clientes`: medidas opcionales del cliente (altura, busto, cintura y cadera, en cm). Columnas **nulas**:
  el código desplegado sigue escribiendo `clientes` sin ellas entre la migración y el push (defecto 55).
  `clientes` es global: las medidas valen en todas las tiendas.
- `guia_tallas`: guía de tallas de cada empresa por categoría, con rangos por medida. Tabla de empresa:
  `id_tenant` con el valor por defecto del contexto, `UNIQUE (id_tenant, pk)`, FK compuesta hacia
  `categorias` y política `aislamiento_tenant`. `id_talla` apunta al catálogo global de tallas.

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-14
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0024"
down_revision: Union[str, None] = "0023"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

S = "fashionstore"
ROL_APP = "fashionstore_app"
TENANT = "NULLIF(current_setting('app.id_tenant', true), '')::bigint"
PLATAFORMA = "(current_setting('app.modo_plataforma', true) = 'on')"
TABLA = "guia_tallas"
SECUENCIA = "guia_tallas_id_guia_seq"


def _par(medida: str) -> str:
    return (f"(({medida}_min IS NULL) = ({medida}_max IS NULL)) AND "
            f"({medida}_min IS NULL OR ({medida}_min BETWEEN 50 AND 200 AND {medida}_max BETWEEN 50 AND 200 "
            f"AND {medida}_min <= {medida}_max))")


def upgrade() -> None:
    op.execute(f"""
        ALTER TABLE {S}.clientes
            ADD COLUMN altura_cm  SMALLINT,
            ADD COLUMN busto_cm   SMALLINT,
            ADD COLUMN cintura_cm SMALLINT,
            ADD COLUMN cadera_cm  SMALLINT,
            ADD CONSTRAINT chk_clientes_altura CHECK (altura_cm IS NULL OR altura_cm BETWEEN 120 AND 220),
            ADD CONSTRAINT chk_clientes_medidas CHECK (
                (busto_cm   IS NULL OR busto_cm   BETWEEN 50 AND 200) AND
                (cintura_cm IS NULL OR cintura_cm BETWEEN 50 AND 200) AND
                (cadera_cm  IS NULL OR cadera_cm  BETWEEN 50 AND 200))
    """)

    op.execute(f"""
        CREATE TABLE {S}.{TABLA} (
            id_guia       BIGSERIAL PRIMARY KEY,
            id_tenant     BIGINT   NOT NULL DEFAULT {TENANT}
                          CONSTRAINT fk_guia_tallas_tenant REFERENCES {S}.tenants(id_tenant),
            id_categoria  INTEGER  NOT NULL,
            id_talla      INTEGER  NOT NULL CONSTRAINT fk_guia_tallas_talla REFERENCES {S}.tallas(id_talla),
            busto_min     SMALLINT,
            busto_max     SMALLINT,
            cintura_min   SMALLINT,
            cintura_max   SMALLINT,
            cadera_min    SMALLINT,
            cadera_max    SMALLINT,
            CONSTRAINT uq_guia_tallas_tenant_pk UNIQUE (id_tenant, id_guia),
            CONSTRAINT uq_guia_tallas UNIQUE (id_tenant, id_categoria, id_talla),
            CONSTRAINT fk_guia_tallas_categoria FOREIGN KEY (id_tenant, id_categoria)
                REFERENCES {S}.categorias (id_tenant, id_categoria) ON DELETE CASCADE,
            CONSTRAINT chk_guia_tallas_rangos CHECK ({_par('busto')} AND {_par('cintura')} AND {_par('cadera')}),
            CONSTRAINT chk_guia_tallas_alguna CHECK (
                busto_min IS NOT NULL OR cintura_min IS NOT NULL OR cadera_min IS NOT NULL)
        )
    """)

    estandar = f"id_tenant = {TENANT} OR {PLATAFORMA}"
    op.execute(f"ALTER TABLE {S}.{TABLA} ENABLE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY aislamiento_tenant ON {S}.{TABLA} USING ({estandar}) WITH CHECK ({estandar})")
    op.execute(f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{ROL_APP}') THEN
                GRANT SELECT, INSERT, UPDATE, DELETE ON {S}.{TABLA} TO {ROL_APP};
                GRANT USAGE, SELECT, UPDATE ON SEQUENCE {S}.{SECUENCIA} TO {ROL_APP};
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.execute(f"DROP TABLE IF EXISTS {S}.{TABLA}")
    op.execute(f"""
        ALTER TABLE {S}.clientes
            DROP CONSTRAINT IF EXISTS chk_clientes_medidas,
            DROP CONSTRAINT IF EXISTS chk_clientes_altura,
            DROP COLUMN IF EXISTS cadera_cm,
            DROP COLUMN IF EXISTS cintura_cm,
            DROP COLUMN IF EXISTS busto_cm,
            DROP COLUMN IF EXISTS altura_cm
    """)
