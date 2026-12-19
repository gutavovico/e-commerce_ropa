"""Esquemas de CU-I06. Importes en `Decimal` (FastAPI los serializa como cadena)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional

from pydantic import BaseModel


class UsoPlanOut(BaseModel):
    recurso: str          # sucursales | empleados
    uso: int
    limite: Optional[int]  # None = sin límite
    oportunidad: bool


class EmpresaSaludOut(BaseModel):
    id_tenant: int
    codigo: str
    nombre: str
    estado: str
    plan: Optional[str]
    puntaje: Optional[int]  # None: empresa dada de baja (no puntúa)
    semaforo: str           # sana | observacion | riesgo | baja
    motivos: List[str]
    es_nueva: bool
    oportunidad_plan: bool
    componentes: Dict[str, int]
    uso_plan: List[UsoPlanOut]


class ResumenSaludOut(BaseModel):
    por_semaforo: Dict[str, int]
    ingreso_mensual_estimado: Decimal
    moneda: str
    vencen_15_dias: int
    ventas_30: int
    ventas_30_previos: int
    oportunidades_plan: int
    generado_en: datetime


class PanelSaludOut(BaseModel):
    resumen: ResumenSaludOut
    empresas: List[EmpresaSaludOut]


class SenalesOut(BaseModel):
    ventas_30: int
    ventas_30_previos: int
    monto_30: Decimal
    ultimo_acceso_personal: Optional[datetime]
    dias_sin_acceso: Optional[int]
    eventos_30: int
    estado_suscripcion: Optional[str]
    fecha_vencimiento: Optional[date]
    dias_para_vencer: Optional[int]


class VentaSemanaOut(BaseModel):
    semana: date  # lunes de la semana
    ventas: int
    monto: Decimal


class DetalleSaludOut(BaseModel):
    empresa: EmpresaSaludOut
    senales: SenalesOut
    moneda: str
    ventas_semanales: List[VentaSemanaOut]
    generado_en: datetime
