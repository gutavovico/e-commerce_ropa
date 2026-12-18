"""Esquemas Pydantic de CU-I03 · Armado de outfits."""

from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

Rol = Literal["superior", "inferior", "completa", "abrigo", "accesorio"]


class VarianteLookOut(BaseModel):
    id_variante: int
    id_talla: int
    talla: str
    color: str
    disponible: bool


class PrendaLookOut(BaseModel):
    id_producto: int
    nombre: str
    precio: Decimal
    imagen_url: Optional[str] = None
    rol: Rol
    variantes: List[VarianteLookOut]
    id_talla_recomendada: Optional[int] = None


class LookOut(BaseModel):
    id_look: Optional[int] = None
    curado: bool = False
    nombre: Optional[str] = None
    motivos: List[str]
    total: Decimal
    moneda: str
    prendas: List[PrendaLookOut]


class LooksOut(BaseModel):
    looks: List[LookOut]


class CategoriaRolOut(BaseModel):
    id_categoria: int
    nombre: str
    id_categoria_padre: Optional[int] = None
    rol_outfit: Optional[Rol] = None
    rol_efectivo: Optional[Rol] = None


class RolCategoriaIn(BaseModel):
    rol_outfit: Optional[Rol] = None


class PrendaCuradaOut(BaseModel):
    id_producto: int
    nombre: str
    rol: Optional[Rol] = None


class LookCuradoOut(BaseModel):
    id_look: int
    nombre: str
    activo: bool
    prendas: List[PrendaCuradaOut]


class LookCuradoIn(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=120)
    activo: bool = True
    ids_producto: List[int] = Field(..., min_length=2, max_length=4)
