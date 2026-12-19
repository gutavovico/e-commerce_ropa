"""Servicio de CU-I06: panel de salud de las empresas (solo lectura, modo plataforma)."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Tuple

from sqlalchemy.orm import Session

from core.errors import NotFoundError
from core.moneda import MONEDA_POR_DEFECTO
from core.tiempo import ahora, hoy, inicio_del_dia

from . import motor
from .esquemas import (
    DetalleSaludOut, EmpresaSaludOut, PanelSaludOut, ResumenSaludOut, SenalesOut, UsoPlanOut, VentaSemanaOut,
)
from .repositorio import SaludEmpresasRepositorio as Repo

DIAS_NUEVA = 30
DIAS_VENCE_PRONTO = 15
SEMANAS = 8
ORDEN = {"riesgo": 0, "observacion": 1, "sana": 2, "baja": 3}


class _Datos:
    """Todas las señales de la plataforma, leídas una vez (una consulta por señal)."""

    def __init__(self, db: Session):
        self.hoy: date = hoy()
        self.ahora: datetime = ahora()
        corte = inicio_del_dia(self.hoy - timedelta(days=30))
        previo = inicio_del_dia(self.hoy - timedelta(days=60))
        manana = inicio_del_dia(self.hoy + timedelta(days=1))
        self.empresas = Repo.empresas(db)
        self.ventas = Repo.ventas_en(db, corte, manana)
        self.ventas_previas = Repo.ventas_en(db, previo, corte)
        self.accesos = Repo.ultimo_acceso_personal(db)
        self.eventos = Repo.eventos_desde(db, corte)
        self.suscripciones = Repo.suscripciones(db)
        self.uso = Repo.uso(db)


def _vigente(susc: Any, hoy_: date) -> bool:
    """Misma regla que P2-CU05: en prueba o activa y dentro de sus fechas."""
    return bool(susc) and susc["estado"] in ("prueba", "activa") and susc["fecha_inicio"] <= hoy_ <= susc["fecha_vencimiento"]


def _empresa(d: _Datos, emp: Any) -> Tuple[EmpresaSaludOut, SenalesOut]:
    t = emp["id_tenant"]
    susc = d.suscripciones.get(t)
    vigente = _vigente(susc, d.hoy)
    ultimo = d.accesos.get(t)
    dias_sin_acceso = max(0, (d.ahora - ultimo).days) if ultimo else None
    dias_para_vencer = (susc["fecha_vencimiento"] - d.hoy).days if susc else None
    creado = emp["creado_en"]
    es_nueva = bool(creado) and (d.ahora - creado).days < DIAS_NUEVA
    n30, monto30 = d.ventas.get(t, (0, Decimal("0")))
    n_prev, _ = d.ventas_previas.get(t, (0, Decimal("0")))
    eventos = d.eventos.get(t, 0)

    uso_t = d.uso.get(t, {})
    uso_plan = [
        UsoPlanOut(recurso=r, uso=uso_t.get(r, 0), limite=(susc[col] if susc else None),
                   oportunidad=motor.oportunidad(uso_t.get(r, 0), susc[col] if susc else None))
        for r, col in (("sucursales", "max_sucursales_activas"), ("empleados", "max_empleados"))
    ]

    if emp["estado"] == "baja":
        puntaje, semaforo, motivos, componentes = None, "baja", ["Empresa dada de baja"], {}
    else:
        salud = motor.puntuar(motor.Senales(
            ventas_30=n30, ventas_30_previos=n_prev, dias_sin_acceso=dias_sin_acceso, eventos_30=eventos,
            dias_para_vencer=dias_para_vencer, suscripcion_vigente=vigente, es_nueva=es_nueva,
        ))
        puntaje, semaforo, motivos, componentes = salud.puntaje, salud.semaforo, salud.motivos, salud.componentes
        if emp["estado"] == "suspendida":
            motivos = ["Empresa suspendida", *motivos]

    salida = EmpresaSaludOut(
        id_tenant=t, codigo=emp["codigo"], nombre=emp["nombre"], estado=emp["estado"],
        plan=susc["plan"] if susc else None, puntaje=puntaje, semaforo=semaforo, motivos=motivos,
        es_nueva=es_nueva, oportunidad_plan=emp["estado"] != "baja" and any(u.oportunidad for u in uso_plan),
        componentes=componentes, uso_plan=uso_plan,
    )
    senales = SenalesOut(
        ventas_30=n30, ventas_30_previos=n_prev, monto_30=Decimal(monto30).quantize(Decimal("0.01")), ultimo_acceso_personal=ultimo,
        dias_sin_acceso=dias_sin_acceso, eventos_30=eventos, estado_suscripcion=susc["estado"] if susc else None,
        fecha_vencimiento=susc["fecha_vencimiento"] if susc else None, dias_para_vencer=dias_para_vencer,
    )
    return salida, senales


class SaludEmpresasServicio:
    @staticmethod
    def panel(db: Session) -> PanelSaludOut:
        d = _Datos(db)
        empresas: List[EmpresaSaludOut] = [_empresa(d, e)[0] for e in d.empresas]
        empresas.sort(key=lambda e: (ORDEN[e.semaforo], e.puntaje if e.puntaje is not None else 101, e.nombre))

        por_semaforo: Dict[str, int] = {"sana": 0, "observacion": 0, "riesgo": 0, "baja": 0}
        ingreso = Decimal("0.00")
        vencen = 0
        for e in d.empresas:
            susc = d.suscripciones.get(e["id_tenant"])
            if e["estado"] != "baja" and _vigente(susc, d.hoy):
                ingreso += Decimal(susc["precio_mensual"] or 0)
                if (susc["fecha_vencimiento"] - d.hoy).days <= DIAS_VENCE_PRONTO:
                    vencen += 1
        for e in empresas:
            por_semaforo[e.semaforo] += 1

        activas = {e["id_tenant"] for e in d.empresas if e["estado"] != "baja"}
        return PanelSaludOut(
            resumen=ResumenSaludOut(
                por_semaforo=por_semaforo, ingreso_mensual_estimado=ingreso.quantize(Decimal("0.01")),
                moneda=MONEDA_POR_DEFECTO, vencen_15_dias=vencen,
                ventas_30=sum(n for t, (n, _) in d.ventas.items() if t in activas),
                ventas_30_previos=sum(n for t, (n, _) in d.ventas_previas.items() if t in activas),
                oportunidades_plan=sum(1 for e in empresas if e.oportunidad_plan),
                generado_en=d.ahora,
            ),
            empresas=empresas,
        )

    @staticmethod
    def detalle(db: Session, id_tenant: int) -> DetalleSaludOut:
        d = _Datos(db)
        emp = next((e for e in d.empresas if e["id_tenant"] == id_tenant), None)
        if emp is None:
            raise NotFoundError(f"La empresa #{id_tenant} no existe.", code="EMPRESA_NO_ENCONTRADA")
        salida, senales = _empresa(d, emp)

        lunes = d.hoy - timedelta(days=d.hoy.weekday())
        semanas = [lunes - timedelta(weeks=i) for i in range(SEMANAS - 1, -1, -1)]
        por_semana = Repo.ventas_semanales(db, id_tenant, inicio_del_dia(semanas[0]))
        return DetalleSaludOut(
            empresa=salida, senales=senales,
            moneda=Repo.moneda(db, id_tenant) or MONEDA_POR_DEFECTO,
            ventas_semanales=[
                VentaSemanaOut(semana=s, ventas=por_semana.get(s, (0, 0))[0],
                               monto=Decimal(por_semana.get(s, (0, Decimal("0")))[1]).quantize(Decimal("0.01")))
                for s in semanas
            ],
            generado_en=d.ahora,
        )
