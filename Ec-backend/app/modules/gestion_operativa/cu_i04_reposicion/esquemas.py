"""DTOs de CU-I04 (`/api/v1/reposicion`)."""

from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field, model_validator


class PrediccionMlOut(BaseModel):
    demanda_esperada: int
    periodo: str


class ReposicionOut(BaseModel):
    id_sucursal: int
    sucursal: str
    id_variante: int
    sku: str
    producto: str
    talla: Optional[str]
    color: Optional[str]
    id_temporada: int
    disponible: int
    stock_minimo: int
    vendidas: int
    ventas_diarias: Decimal
    cobertura_dias: Optional[Decimal]
    sugerido: int
    prediccion_ml: Optional[PrediccionMlOut]


class TransferenciaSugeridaOut(BaseModel):
    id_sucursal_origen: int
    origen: str
    id_sucursal_destino: int
    destino: str
    id_variante: int
    sku: str
    producto: str
    talla: Optional[str]
    color: Optional[str]
    id_temporada: int
    cantidad: int
    motivo: str
    # Solo quien entrega aprueba (R7): el administrador, o el encargado si el origen es suyo.
    puede_aprobar: bool


class ReposicionResultadoOut(BaseModel):
    ventana: int
    objetivo: int
    reposicion: List[ReposicionOut]
    transferencias: List[TransferenciaSugeridaOut]


class AprobarTransferenciaIn(BaseModel):
    id_sucursal_origen: int = Field(..., gt=0)
    id_sucursal_destino: int = Field(..., gt=0)
    id_variante: int = Field(..., gt=0)
    id_temporada: int = Field(..., gt=0)
    cantidad: int = Field(..., gt=0)

    @model_validator(mode="after")
    def sedes_distintas(self) -> "AprobarTransferenciaIn":
        if self.id_sucursal_origen == self.id_sucursal_destino:
            raise ValueError("La sucursal de origen y la de destino deben ser distintas.")
        return self
