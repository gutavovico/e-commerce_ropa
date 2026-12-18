"""Esquemas Pydantic de CU-I02 · Asesor de talla inteligente."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

MEDIDA_MIN, MEDIDA_MAX = 50, 200


class RecomendacionTallaOut(BaseModel):
    id_talla: int
    codigo: str
    confianza: Literal["alta", "media", "baja"]
    motivos: List[str]


class FilaGuiaOut(BaseModel):
    id_talla: int
    codigo: str
    busto: Optional[List[int]] = None     # [mínimo, máximo]
    cintura: Optional[List[int]] = None
    cadera: Optional[List[int]] = None


class GuiaTallasOut(BaseModel):
    id_categoria: int
    categoria: str
    filas: List[FilaGuiaOut]


class AsesorTallaOut(BaseModel):
    recomendacion: Optional[RecomendacionTallaOut] = None
    sin_recomendacion: Optional[Literal["SIN_SESION", "SIN_DATOS", "TALLA_UNICA"]] = None
    guia: Optional[GuiaTallasOut] = None
    calce: Optional[Literal["pequeno", "grande"]] = None


class FilaGuiaIn(BaseModel):
    """Una talla de la guía. Cada par mínimo/máximo va completo o vacío; al menos una medida (AC-9)."""

    id_talla: int
    busto_min: Optional[int] = Field(None, ge=MEDIDA_MIN, le=MEDIDA_MAX)
    busto_max: Optional[int] = Field(None, ge=MEDIDA_MIN, le=MEDIDA_MAX)
    cintura_min: Optional[int] = Field(None, ge=MEDIDA_MIN, le=MEDIDA_MAX)
    cintura_max: Optional[int] = Field(None, ge=MEDIDA_MIN, le=MEDIDA_MAX)
    cadera_min: Optional[int] = Field(None, ge=MEDIDA_MIN, le=MEDIDA_MAX)
    cadera_max: Optional[int] = Field(None, ge=MEDIDA_MIN, le=MEDIDA_MAX)

    @model_validator(mode="after")
    def _pares(self):
        alguna = False
        for medida in ("busto", "cintura", "cadera"):
            minimo, maximo = getattr(self, f"{medida}_min"), getattr(self, f"{medida}_max")
            if (minimo is None) != (maximo is None):
                raise ValueError(f"El rango de {medida} necesita mínimo y máximo.")
            if minimo is not None:
                alguna = True
                if minimo > maximo:
                    raise ValueError(f"En {medida}, el mínimo no puede superar al máximo.")
        if not alguna:
            raise ValueError("Cada talla de la guía necesita al menos un rango de medida.")
        return self


class GuiaTallasIn(BaseModel):
    filas: List[FilaGuiaIn] = Field(..., min_length=1)


class CalcePrendaOut(BaseModel):
    id_producto: int
    nombre: str
    cambios: int
    a_mayor: int
    a_menor: int
    calce: Optional[Literal["pequeno", "grande"]] = None
