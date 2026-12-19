"""DTOs de CU-I05 (`/api/v1/lista-deseos`)."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class DeseoIn(BaseModel):
    id_talla: Optional[int] = Field(None, gt=0, description="Talla deseada; sin ella, cualquier talla")


class AlertasIn(BaseModel):
    alertas: bool


class DeseoOut(BaseModel):
    id_producto: int
    nombre: str
    imagen_url: Optional[str]
    id_talla: Optional[int]
    talla: Optional[str]
    precio_referencia: Decimal
    precio_actual: Decimal
    moneda: str
    con_stock: bool
    alertas: bool
    creado_en: datetime


class ListaDeseosOut(BaseModel):
    alertas_activas: bool
    items: List[DeseoOut]


class AlertasGlobalOut(BaseModel):
    alertas_activas: bool


class RevisionOut(BaseModel):
    empresas: int
    revisados: int
    avisos_stock: int
    avisos_precio: int
    avisos_promocion: int = 0
