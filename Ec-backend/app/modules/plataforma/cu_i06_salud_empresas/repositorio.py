"""Consultas de solo lectura de CU-I06, en modo plataforma (todas las empresas).

Una consulta agregada por señal (`GROUP BY id_tenant`), nunca una por empresa. Las comparaciones con el enum
`estado_venta` usan `CAST(... AS VARCHAR)` (psycopg 3 envía los literales como VARCHAR).
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List

from sqlalchemy import text
from sqlalchemy.orm import Session

from modules.plataforma.cu12_validar_suscripcion.repositorio import ROLES_EMPLEADO

S = "fashionstore"
PAGADA = "CAST(estado AS VARCHAR) = 'pagada'"


class SaludEmpresasRepositorio:
    @staticmethod
    def empresas(db: Session) -> List[Any]:
        return list(db.execute(text(
            f"SELECT id_tenant, codigo, nombre, estado, creado_en FROM {S}.tenants ORDER BY id_tenant"
        )).mappings())

    @staticmethod
    def ventas_en(db: Session, desde: datetime, hasta: datetime) -> Dict[int, tuple[int, Decimal]]:
        filas = db.execute(text(f"""
            SELECT id_tenant, count(*) AS n, COALESCE(sum(total), 0) AS monto
              FROM {S}.ventas
             WHERE {PAGADA} AND fecha_venta >= :desde AND fecha_venta < :hasta
             GROUP BY id_tenant
        """), {"desde": desde, "hasta": hasta}).all()
        return {r.id_tenant: (int(r.n), Decimal(r.monto)) for r in filas}

    @staticmethod
    def ultimo_acceso_personal(db: Session) -> Dict[int, datetime]:
        filas = db.execute(text(f"""
            SELECT id_tenant, max(ultimo_acceso) AS ultimo
              FROM {S}.usuarios
             WHERE id_tenant IS NOT NULL AND activo AND ultimo_acceso IS NOT NULL AND rol::text = ANY(:roles)
             GROUP BY id_tenant
        """), {"roles": list(ROLES_EMPLEADO)}).all()
        return {r.id_tenant: r.ultimo for r in filas}

    @staticmethod
    def eventos_desde(db: Session, desde: datetime) -> Dict[int, int]:
        filas = db.execute(text(f"""
            SELECT id_tenant, count(*) AS n FROM {S}.bitacora
             WHERE id_tenant IS NOT NULL AND creado_en >= :desde GROUP BY id_tenant
        """), {"desde": desde}).all()
        return {r.id_tenant: int(r.n) for r in filas}

    @staticmethod
    def suscripciones(db: Session) -> Dict[int, Any]:
        """La suscripción más reciente de cada empresa con su plan (misma regla que P2-CU05)."""
        filas = db.execute(text(f"""
            SELECT DISTINCT ON (s.id_tenant) s.id_tenant, s.estado, s.fecha_inicio, s.fecha_vencimiento,
                   p.nombre AS plan, p.precio_mensual, p.max_sucursales_activas, p.max_empleados
              FROM {S}.suscripciones s JOIN {S}.planes p ON p.id_plan = s.id_plan
             ORDER BY s.id_tenant, s.id_suscripcion DESC
        """)).mappings()
        return {r["id_tenant"]: r for r in filas}

    @staticmethod
    def uso(db: Session) -> Dict[int, Dict[str, int]]:
        """Sucursales activas y empleados activos por empresa, con la misma regla que P2-CU12 (`SuscripcionServicio.uso`)."""
        uso: Dict[int, Dict[str, int]] = {}
        for r in db.execute(text(f"SELECT id_tenant, count(*) AS n FROM {S}.sucursales WHERE activa GROUP BY id_tenant")):
            uso.setdefault(r.id_tenant, {})["sucursales"] = int(r.n)
        for r in db.execute(text(
            f"SELECT id_tenant, count(*) AS n FROM {S}.usuarios "
            f"WHERE id_tenant IS NOT NULL AND activo AND rol::text = ANY(:roles) GROUP BY id_tenant"
        ), {"roles": list(ROLES_EMPLEADO)}):
            uso.setdefault(r.id_tenant, {})["empleados"] = int(r.n)
        return uso

    @staticmethod
    def ventas_semanales(db: Session, id_tenant: int, desde: date) -> Dict[date, tuple[int, Decimal]]:
        filas = db.execute(text(f"""
            SELECT date_trunc('week', fecha_venta)::date AS semana, count(*) AS n, COALESCE(sum(total), 0) AS monto
              FROM {S}.ventas
             WHERE id_tenant = :t AND {PAGADA} AND fecha_venta >= :desde
             GROUP BY 1
        """), {"t": id_tenant, "desde": desde}).all()
        return {r.semana: (int(r.n), Decimal(r.monto)) for r in filas}

    @staticmethod
    def moneda(db: Session, id_tenant: int) -> str | None:
        return db.execute(text(f"SELECT moneda FROM {S}.configuracion_tenant WHERE id_tenant = :t"),
                          {"t": id_tenant}).scalar()
