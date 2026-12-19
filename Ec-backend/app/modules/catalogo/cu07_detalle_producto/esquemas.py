"""Esquemas Pydantic para CU07 (Detalle de Producto) y CU08 (Variantes y Características)."""

from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field


class ColorResumenOut(BaseModel):
    """Color disponible para la prenda con código hex e indicador de existencias."""
    id_color: int
    nombre: str
    codigo_hex: Optional[str] = None
    disponible: bool = True
    imagen_url: Optional[str] = None


class TallaResumenOut(BaseModel):
    """Talla normalizada disponible para la prenda con indicador de disponibilidad."""
    id_talla: int
    codigo: str
    orden: int
    disponible: bool = True
    stock_total: int = 0


class VarianteDetalleOut(BaseModel):
    """Variante específica (talla + color) con SKU, precio y stock."""
    id_variante: int
    id_producto: int
    id_talla: int
    talla_codigo: str
    talla_orden: int
    id_color: int
    color_nombre: str
    color_hex: Optional[str] = None
    sku: str
    precio_extra: Decimal = Decimal("0.00")
    precio_final_variante: Decimal
    precio_final: Optional[Decimal] = None
    stock_total_disponible: int = 0
    tiene_stock: bool = True
    imagen_url: Optional[str] = None


class GaleriaTomaOut(BaseModel):
    """Fotografía real de la prenda (hoy, solo `productos.imagen_url`)."""
    url: str
    etiqueta: Optional[str] = None
    orden: int = 1


class PrendaComplementariaOut(BaseModel):
    """Prenda de alta costura sugerida en la sección 'Completa el look atelier'."""
    id_producto: int
    nombre: str
    subtitulo_atelier: Optional[str] = None  # colección o categoría reales
    categoria: Optional[str] = None
    precio_base: Decimal
    precio_final: Decimal
    imagen_url: Optional[str] = None


class ProductoDetalleOut(BaseModel):
    """Ficha de prenda (CU07 + CU08). Solo datos de la base: sin valoraciones, composición, origen ni cuotas
    inventadas (pulido 1)."""
    id_producto: int
    nombre: str
    descripcion: Optional[str] = None
    precio_base: Decimal
    precio_final: Decimal
    tiene_descuento: bool = False
    descuento_monto: Decimal = Decimal("0.00")
    porcentaje_descuento: Optional[int] = None
    subtitulo_atelier: Optional[str] = Field(None, description="Colección real o, si no tiene, categoría")
    etiqueta_badge: Optional[str] = Field(None, description="−N %, ÚLTIMAS UNIDADES o AGOTADA; si no, nulo")
    categoria_id: int
    categoria_nombre: str
    coleccion_id: Optional[int] = None
    coleccion_nombre: Optional[str] = None
    imagen_principal: Optional[str] = None
    galeria: List[GaleriaTomaOut] = Field(default_factory=list)
    modelo_ar_url: Optional[str] = None
    colores_disponibles: List[ColorResumenOut] = Field(default_factory=list)
    tallas_disponibles: List[TallaResumenOut] = Field(default_factory=list)
    variantes: List[VarianteDetalleOut] = Field(default_factory=list)
    piezas_look_complementario: List[PrendaComplementariaOut] = Field(default_factory=list)
    total_guardados: int = 0
