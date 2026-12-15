"""CU-I01 · Búsqueda visual por foto.

Spec: `.specs/changes/CU-I01-busqueda-visual/plan.md` § Migración.

- `atributos_visuales_producto`: atributos visuales de cada prenda (vocabulario cerrado), extraídos con IA
  de su `imagen_url` o corregidos a mano, y la imagen de la que salieron (`imagen_url_indexada`). Una
  prenda solo entra en la búsqueda si esa imagen sigue siendo la vigente.
- Funcionalidad de plan `busqueda_visual`, asignada solo al plan Profesional (P1).

Tabla de empresa: `id_tenant` con el valor por defecto del contexto, `UNIQUE (id_tenant, pk)`, FK
compuesta hacia `productos` y política `aislamiento_tenant`. No toca tablas existentes: el código
desplegado sigue funcionando entre la migración y el push (defecto 55).

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-14
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0023"
down_revision: Union[str, None] = "0022"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

S = "fashionstore"
ROL_APP = "fashionstore_app"
TENANT = "NULLIF(current_setting('app.id_tenant', true), '')::bigint"
PLATAFORMA = "(current_setting('app.modo_plataforma', true) = 'on')"
TABLA = "atributos_visuales_producto"
SECUENCIA = "atributos_visuales_producto_id_atributos_seq"


def upgrade() -> None:
    op.execute(f"""
        CREATE TABLE {S}.{TABLA} (
            id_atributos         BIGSERIAL PRIMARY KEY,
            id_tenant            BIGINT       NOT NULL DEFAULT {TENANT}
                                 CONSTRAINT fk_atributos_visuales_tenant REFERENCES {S}.tenants(id_tenant),
            id_producto          BIGINT       NOT NULL,
            tipo_prenda          VARCHAR(30),
            color_dominante      VARCHAR(30),
            colores_secundarios  VARCHAR(30)[] NOT NULL DEFAULT '{{}}',
            estampado            VARCHAR(30),
            largo                VARCHAR(30),
            silueta              VARCHAR(30),
            manga                VARCHAR(30),
            escote               VARCHAR(30),
            tejido               VARCHAR(30),
            imagen_url_indexada  VARCHAR(500),
            origen               VARCHAR(10)  NOT NULL,
            estado               VARCHAR(10)  NOT NULL,
            motivo_fallo         VARCHAR(200),
            actualizado_en       TIMESTAMPTZ  NOT NULL DEFAULT now(),
            CONSTRAINT uq_atributos_visuales_producto_tenant_pk UNIQUE (id_tenant, id_atributos),
            CONSTRAINT uq_atributos_visuales_producto UNIQUE (id_tenant, id_producto),
            CONSTRAINT fk_atributos_visuales_producto FOREIGN KEY (id_tenant, id_producto)
                REFERENCES {S}.productos (id_tenant, id_producto) ON DELETE CASCADE,
            CONSTRAINT chk_atributos_visuales_origen CHECK (origen IN ('ia', 'manual')),
            CONSTRAINT chk_atributos_visuales_estado CHECK (estado IN ('indexado', 'fallido'))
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

    op.execute(f"""
        INSERT INTO {S}.funcionalidades (codigo, nombre)
        VALUES ('busqueda_visual', 'Búsqueda visual por foto')
        ON CONFLICT (codigo) DO NOTHING
    """)
    op.execute(f"""
        INSERT INTO {S}.plan_funcionalidades (id_plan, codigo_funcionalidad)
        SELECT id_plan, 'busqueda_visual' FROM {S}.planes WHERE nombre = 'Profesional'
        ON CONFLICT DO NOTHING
    """)


def downgrade() -> None:
    op.execute(f"DELETE FROM {S}.plan_funcionalidades WHERE codigo_funcionalidad = 'busqueda_visual'")
    op.execute(f"DELETE FROM {S}.funcionalidades WHERE codigo = 'busqueda_visual'")
    op.execute(f"DROP TABLE IF EXISTS {S}.{TABLA}")
