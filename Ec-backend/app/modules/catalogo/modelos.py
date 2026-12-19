"""Modelos ORM de SQLAlchemy 2.0 para el paquete de Catálogo y Exploración.

Mapea las tablas del esquema `fashionstore` definidas en SI2-Parcial1.md:
- categorias
- temporadas
- colecciones
- tallas
- colores
- productos
- variantes_producto
- inventario_sucursal
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    FetchedValue,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from core.database import Base

# Enums existentes en PostgreSQL
tipo_temporada_enum = PG_ENUM(
    "primavera_verano",
    "otono_invierno",
    "escolar",
    "promocion_especial",
    "nueva_coleccion",
    name="tipo_temporada",
    schema="fashionstore",
    create_type=False,
)

estado_prenda_stock_enum = PG_ENUM(
    "disponible",
    "reservada",
    "vendida",
    "agotada",
    "proxima_ingreso",
    "devuelta",
    name="estado_prenda_stock",
    schema="fashionstore",
    create_type=False,
)

tipo_venta_enum = PG_ENUM(
    "presencial",
    "digital_web",
    "digital_movil",
    name="tipo_venta",
    schema="fashionstore",
    create_type=False,
)

estado_venta_enum = PG_ENUM(
    "pendiente",
    "pagada",
    "anulada",
    "devuelta",
    name="estado_venta",
    schema="fashionstore",
    create_type=False,
)


class CategoriaORM(Base):
    """Mapeo de la tabla `fashionstore.categorias`."""

    __tablename__ = "categorias"
    # P2-CU13 (F2): empresa de la fila; si el código no la indica, la pone PostgreSQL
    # con el contexto de la transacción (`app.id_tenant`).
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    __table_args__ = {"schema": "fashionstore"}

    id_categoria: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    id_categoria_padre: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("fashionstore.categorias.id_categoria"), nullable=True
    )
    # CU-I03 (migración 0025): rol en un look; nulo = la categoría no entra en looks (o hereda el del padre).
    rol_outfit: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    categoria_padre: Mapped[Optional["CategoriaORM"]] = relationship(
        "CategoriaORM", remote_side=[id_categoria], back_populates="subcategorias"
    )
    subcategorias: Mapped[List["CategoriaORM"]] = relationship(
        "CategoriaORM", back_populates="categoria_padre"
    )
    productos: Mapped[List["ProductoORM"]] = relationship("ProductoORM", back_populates="categoria")


class TemporadaORM(Base):
    """Mapeo de la tabla `fashionstore.temporadas`."""

    __tablename__ = "temporadas"
    # P2-CU13 (F2): empresa de la fila; si el código no la indica, la pone PostgreSQL
    # con el contexto de la transacción (`app.id_tenant`).
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    __table_args__ = (
        CheckConstraint("fecha_fin > fecha_inicio", name="chk_temporadas_fechas_orden"),
        CheckConstraint("anio >= 2020", name="chk_temporadas_anio_valido"),
        {"schema": "fashionstore", "extend_existing": True},
    )

    id_temporada: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    tipo: Mapped[Optional[str]] = mapped_column(tipo_temporada_enum, nullable=True)
    anio: Mapped[int] = mapped_column(Integer, nullable=False, default=2026)
    fecha_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_fin: Mapped[date] = mapped_column(Date, nullable=False)
    estado_activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    activa = synonym("estado_activo")

    colecciones: Mapped[List["ColeccionORM"]] = relationship(
        "ColeccionORM", back_populates="temporada", cascade="all, delete-orphan"
    )

    def __init__(self, **kwargs):
        if "activa" in kwargs and "estado_activo" not in kwargs:
            kwargs["estado_activo"] = kwargs.pop("activa")
        super().__init__(**kwargs)


from modules.gestion_operativa.cu25_proveedores.modelos import ProveedorORM


class ColeccionORM(Base):
    """Mapeo de la tabla `fashionstore.colecciones`."""

    __tablename__ = "colecciones"
    # P2-CU13 (F2): empresa de la fila; si el código no la indica, la pone PostgreSQL
    # con el contexto de la transacción (`app.id_tenant`).
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    __table_args__ = (
        UniqueConstraint("id_temporada", "nombre", name="uq_colecciones_temporada_nombre"),
        {"schema": "fashionstore", "extend_existing": True},
    )

    id_coleccion: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_temporada: Mapped[int] = mapped_column(
        Integer, ForeignKey("fashionstore.temporadas.id_temporada"), nullable=False, index=True
    )
    id_proveedor: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("fashionstore.proveedores.id_proveedor"), nullable=True, index=True
    )
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    descripcion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estado_activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    temporada: Mapped["TemporadaORM"] = relationship("TemporadaORM", back_populates="colecciones")
    proveedor: Mapped[Optional["ProveedorORM"]] = relationship(
        "modules.gestion_operativa.cu25_proveedores.modelos.ProveedorORM",
        back_populates="colecciones",
    )
    productos: Mapped[List["ProductoORM"]] = relationship("ProductoORM", back_populates="coleccion")


class TallaORM(Base):
    """Mapeo de la tabla `fashionstore.tallas`."""

    __tablename__ = "tallas"
    __table_args__ = {"schema": "fashionstore"}

    id_talla: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    orden: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)


class ColorORM(Base):
    """Mapeo de la tabla `fashionstore.colores`."""

    __tablename__ = "colores"
    __table_args__ = {"schema": "fashionstore"}

    id_color: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    codigo_hex: Mapped[Optional[str]] = mapped_column(String(7), nullable=True)


class ProductoORM(Base):
    """Mapeo de la tabla `fashionstore.productos`."""

    __tablename__ = "productos"
    # P2-CU13 (F2): empresa de la fila; si el código no la indica, la pone PostgreSQL
    # con el contexto de la transacción (`app.id_tenant`).
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    __table_args__ = {"schema": "fashionstore"}

    id_producto: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_categoria: Mapped[int] = mapped_column(
        Integer, ForeignKey("fashionstore.categorias.id_categoria"), nullable=False, index=True
    )
    id_coleccion: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("fashionstore.colecciones.id_coleccion"), nullable=True, index=True
    )
    id_proveedor: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    descripcion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    precio_base: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    imagen_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    modelo_ar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    categoria: Mapped["CategoriaORM"] = relationship("CategoriaORM", back_populates="productos")
    coleccion: Mapped[Optional["ColeccionORM"]] = relationship(
        "ColeccionORM", back_populates="productos"
    )
    variantes: Mapped[List["VarianteProductoORM"]] = relationship(
        "VarianteProductoORM", back_populates="producto", cascade="all, delete-orphan"
    )


class VarianteProductoORM(Base):
    """Mapeo de la tabla `fashionstore.variantes_producto`."""

    __tablename__ = "variantes_producto"
    # P2-CU13 (F2): empresa de la fila; si el código no la indica, la pone PostgreSQL
    # con el contexto de la transacción (`app.id_tenant`).
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    __table_args__ = (
        UniqueConstraint("id_producto", "id_talla", "id_color", name="uq_variante_producto_talla_color"),
        {"schema": "fashionstore"},
    )

    id_variante: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_producto: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("fashionstore.productos.id_producto", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    id_talla: Mapped[int] = mapped_column(
        Integer, ForeignKey("fashionstore.tallas.id_talla"), nullable=False, index=True
    )
    id_color: Mapped[int] = mapped_column(
        Integer, ForeignKey("fashionstore.colores.id_color"), nullable=False, index=True
    )
    sku: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    precio_extra: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    producto: Mapped["ProductoORM"] = relationship("ProductoORM", back_populates="variantes")
    talla: Mapped["TallaORM"] = relationship("TallaORM")
    color: Mapped["ColorORM"] = relationship("ColorORM")
    inventarios: Mapped[List["InventarioSucursalORM"]] = relationship(
        "InventarioSucursalORM", back_populates="variante"
    )


class InventarioSucursalORM(Base):
    """Mapeo de la tabla `fashionstore.inventario_sucursal`."""

    __tablename__ = "inventario_sucursal"
    # P2-CU13 (F2): empresa de la fila; si el código no la indica, la pone PostgreSQL
    # con el contexto de la transacción (`app.id_tenant`).
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    __table_args__ = (
        UniqueConstraint("id_sucursal", "id_variante", "id_temporada", name="uq_inventario_sucursal_variante_temporada"),
        CheckConstraint("cantidad_disponible >= 0", name="chk_inventario_disponible_positivo"),
        CheckConstraint("cantidad_reservada >= 0", name="chk_inventario_reservada_positivo"),
        CheckConstraint("stock_minimo >= 0", name="chk_inventario_stock_minimo_positivo"),
        CheckConstraint("stock_alerta >= 0", name="chk_inventario_stock_alerta_positivo"),
        {"schema": "fashionstore", "extend_existing": True},
    )

    id_inventario: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_variante: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("fashionstore.variantes_producto.id_variante"),
        nullable=False,
        index=True,
    )
    id_sucursal: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("fashionstore.sucursales.id_sucursal"),
        nullable=False,
        index=True,
    )
    id_temporada: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("fashionstore.temporadas.id_temporada"),
        nullable=False,
        default=1,
    )
    cantidad_disponible: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cantidad_reservada: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock_minimo: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock_alerta: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    estado: Mapped[str] = mapped_column(
        estado_prenda_stock_enum, nullable=False, default="disponible", index=True
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    variante: Mapped["VarianteProductoORM"] = relationship(
        "VarianteProductoORM", back_populates="inventarios"
    )
    sucursal = relationship(
        "SucursalORM",
        foreign_keys=[id_sucursal],
        lazy="selectin",
    )


from modules.gestion_operativa.modelos import CiudadORM, SucursalORM
from modules.comercial.cu28_ventas_reservas.modelos import VentaDetalleORM, VentaORM



class RecomendacionIAORM(Base):
    """Mapeo de la tabla `fashionstore.recomendaciones_ia`."""

    __tablename__ = "recomendaciones_ia"
    # P2-CU13 (F2): empresa de la fila; si el código no la indica, la pone PostgreSQL
    # con el contexto de la transacción (`app.id_tenant`).
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    __table_args__ = {"schema": "fashionstore", "extend_existing": True}

    id_recomendacion: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_cliente: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("fashionstore.clientes.id_cliente"), nullable=False, index=True
    )
    id_producto: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("fashionstore.productos.id_producto"), nullable=False, index=True
    )
    score_relevancia: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    motivo: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    generado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    producto: Mapped["ProductoORM"] = relationship("ProductoORM")


class AtributosVisualesProductoORM(Base):
    """Mapeo de `fashionstore.atributos_visuales_producto` (CU-I01, migración `0023`).

    Atributos visuales de una prenda con el vocabulario cerrado de
    `cu_i01_busqueda_visual/vocabulario.py`. La prenda solo entra en la búsqueda visual si
    `estado = 'indexado'` e `imagen_url_indexada` coincide con su `imagen_url` vigente.
    """

    __tablename__ = "atributos_visuales_producto"
    __table_args__ = (
        UniqueConstraint("id_tenant", "id_producto", name="uq_atributos_visuales_producto"),
        CheckConstraint("origen IN ('ia', 'manual')", name="chk_atributos_visuales_origen"),
        CheckConstraint("estado IN ('indexado', 'fallido')", name="chk_atributos_visuales_estado"),
        {"schema": "fashionstore"},
    )

    id_atributos: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    id_producto: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("fashionstore.productos.id_producto"), nullable=False
    )
    tipo_prenda: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    color_dominante: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    colores_secundarios: Mapped[List[str]] = mapped_column(
        ARRAY(String(30)), nullable=False, server_default=text("'{}'")
    )
    estampado: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    largo: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    silueta: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    manga: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    escote: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    tejido: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    imagen_url_indexada: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    origen: Mapped[str] = mapped_column(String(10), nullable=False)
    estado: Mapped[str] = mapped_column(String(10), nullable=False)
    motivo_fallo: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class GuiaTallaORM(Base):
    """Mapeo de `fashionstore.guia_tallas` (CU-I02, migración `0024`): rangos en cm de una talla para una
    categoría de la empresa. Cada par mínimo/máximo va completo o vacío."""

    __tablename__ = "guia_tallas"
    __table_args__ = (
        UniqueConstraint("id_tenant", "id_categoria", "id_talla", name="uq_guia_tallas"),
        {"schema": "fashionstore"},
    )

    id_guia: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    id_categoria: Mapped[int] = mapped_column(
        Integer, ForeignKey("fashionstore.categorias.id_categoria"), nullable=False
    )
    id_talla: Mapped[int] = mapped_column(Integer, ForeignKey("fashionstore.tallas.id_talla"), nullable=False)
    busto_min: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    busto_max: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    cintura_min: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    cintura_max: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    cadera_min: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    cadera_max: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)


class LookORM(Base):
    """Look curado por el administrador (CU-I03, migración `0025`)."""

    __tablename__ = "looks"
    __table_args__ = (UniqueConstraint("id_tenant", "nombre", name="uq_looks_nombre"), {"schema": "fashionstore"})

    id_look: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    prendas: Mapped[List["LookPrendaORM"]] = relationship(
        "LookPrendaORM", cascade="all, delete-orphan", order_by="LookPrendaORM.id_look_prenda"
    )


class LookPrendaORM(Base):
    """Prenda de un look curado (CU-I03)."""

    __tablename__ = "look_prendas"
    __table_args__ = (
        UniqueConstraint("id_tenant", "id_look", "id_producto", name="uq_look_prendas"),
        {"schema": "fashionstore"},
    )

    id_look_prenda: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    id_look: Mapped[int] = mapped_column(BigInteger, ForeignKey("fashionstore.looks.id_look"), nullable=False)
    id_producto: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("fashionstore.productos.id_producto"), nullable=False
    )


from modules.comercial.cu27_promociones.modelos import PromocionORM, PromocionProductoORM



class ListaDeseoORM(Base):
    """Prenda en la lista de deseos de un cliente en una tienda (CU-I05, migración `0026`)."""

    __tablename__ = "lista_deseos"
    __table_args__ = (
        UniqueConstraint("id_tenant", "id_cliente", "id_producto", name="uq_lista_deseos_cliente_producto"),
        {"schema": "fashionstore"},
    )

    id_deseo: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=FetchedValue())
    id_cliente: Mapped[int] = mapped_column(BigInteger, nullable=False)
    id_producto: Mapped[int] = mapped_column(BigInteger, nullable=False)
    id_talla: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("fashionstore.tallas.id_talla"), nullable=True)
    alertas: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    precio_referencia: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    precio_observado: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    con_stock: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # R9: promociones con cupón ya avisadas para esta prenda (una vez por promoción).
    promociones_avisadas: Mapped[list] = mapped_column(ARRAY(Integer), nullable=False, default=list)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
