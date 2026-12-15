"""Esquemas Pydantic de CU-I01 · Búsqueda visual por foto."""

from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from .vocabulario import ATRIBUTOS, normalizar_colores, normalizar_valor


class AtributosVisuales(BaseModel):
    tipo_prenda: Optional[str] = None
    color_dominante: Optional[str] = None
    colores_secundarios: List[str] = Field(default_factory=list)
    estampado: Optional[str] = None
    largo: Optional[str] = None
    silueta: Optional[str] = None
    manga: Optional[str] = None
    escote: Optional[str] = None
    tejido: Optional[str] = None


class AtributosVisualesIn(AtributosVisuales):
    """Corrección manual (AC-13): cada valor debe pertenecer al vocabulario; si no, 422."""

    @field_validator(*ATRIBUTOS)
    @classmethod
    def _en_vocabulario(cls, valor, info):
        if valor is None:
            return None
        normalizado = normalizar_valor(info.field_name, valor)
        if normalizado is None:
            raise ValueError(f"Valor no permitido para {info.field_name}: {valor!r}")
        return normalizado

    @field_validator("colores_secundarios")
    @classmethod
    def _colores_en_vocabulario(cls, valores):
        normalizados = normalizar_colores(valores)
        if len(normalizados) != len(set(v.strip().lower() for v in valores)):
            raise ValueError("Hay colores secundarios fuera del vocabulario o más de tres.")
        return normalizados


class EstadoBusquedaVisualOut(BaseModel):
    disponible: bool
    motivo: Optional[Literal["SIN_IA", "PLAN"]] = None


class SucursalStockOut(BaseModel):
    id_sucursal: int
    nombre: str
    cantidad: int


class ResultadoVisualOut(BaseModel):
    id_producto: int
    nombre: str
    precio: Decimal
    moneda: str
    imagen_url: Optional[str] = None
    puntuacion: int = Field(..., ge=0, le=100)
    coincidencias: List[str]
    disponible: bool
    sucursales: List[SucursalStockOut]


class BusquedaVisualOut(BaseModel):
    atributos_reconocidos: AtributosVisuales
    resultados: List[ResultadoVisualOut]


class FalloIndexacionOut(BaseModel):
    id_producto: int
    motivo: str


class IndexacionOut(BaseModel):
    indexadas: int
    fallidas: List[FalloIndexacionOut]
    pendientes_restantes: int


class PrendaIndiceOut(BaseModel):
    id_producto: int
    nombre: str
    imagen_url: Optional[str] = None
    estado: Literal["pendiente", "indexado", "fallido"]
    origen: Optional[Literal["ia", "manual"]] = None
    atributos: Optional[AtributosVisuales] = None
    motivo_fallo: Optional[str] = None
