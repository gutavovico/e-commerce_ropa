"""Router de CU-I01 · Búsqueda visual por foto (`/api/v1/busqueda-visual`). Solo HTTP."""

from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import get_optional_current_user, require_roles
from modules.autenticacion_seguridad.modelos import UsuarioORM

from .esquemas import (
    AtributosVisualesIn,
    BusquedaVisualOut,
    EstadoBusquedaVisualOut,
    IndexacionOut,
    PrendaIndiceOut,
)
from .servicio import MAX_BYTES_FOTO, BusquedaVisualServicio, IndiceVisualServicio

router = APIRouter(prefix="/busqueda-visual", tags=["CU-I01 Búsqueda visual"])
solo_administrador = require_roles(["administrador"])


def ip_cliente(request: Request) -> Optional[str]:
    """Primera IP de `X-Forwarded-For` (Render y Vercel van por delante del backend); si no hay,
    la conexión directa. Puede falsificarse: por eso existe además el límite por empresa."""
    reenviada = request.headers.get("x-forwarded-for")
    if reenviada:
        return reenviada.split(",")[0].strip() or None
    return request.client.host if request.client else None


@router.get("/estado", response_model=EstadoBusquedaVisualOut, summary="¿Está disponible la búsqueda por foto?")
def estado(db: Session = Depends(get_db)) -> EstadoBusquedaVisualOut:
    return BusquedaVisualServicio.estado(db)


@router.post("", response_model=BusquedaVisualOut, summary="Buscar prendas parecidas a una foto (CU-I01)")
async def buscar(
    request: Request,
    foto: UploadFile = File(..., description="JPEG, PNG o WebP de hasta 5 MB"),
    canal: Literal["web", "movil"] = Form("web"),
    db: Session = Depends(get_db),
    usuario: Optional[UsuarioORM] = Depends(get_optional_current_user),
) -> BusquedaVisualOut:
    ip = ip_cliente(request)
    clave = f"usuario:{usuario.id_usuario}" if usuario else f"ip:{ip or 'desconocida'}"
    BusquedaVisualServicio.comprobar_limite(db, clave)  # AC-10, antes de leer el archivo
    contenido = await foto.read(MAX_BYTES_FOTO + 1)
    return BusquedaVisualServicio.buscar(
        db,
        contenido,
        canal,
        id_usuario=usuario.id_usuario if usuario else None,
        usuario_nombre=getattr(usuario, "email", None) if usuario else None,
        direccion_ip=ip,
    )


@router.get("/indice", response_model=List[PrendaIndiceOut], summary="Prendas y su estado en el índice visual")
def listar_indice(
    estado: Optional[Literal["pendiente", "indexado", "fallido"]] = Query(None),
    db: Session = Depends(get_db),
    _: UsuarioORM = Depends(solo_administrador),
) -> List[PrendaIndiceOut]:
    return IndiceVisualServicio.listar(db, estado)


@router.post("/indice", response_model=IndexacionOut, summary="Indexar un lote de prendas pendientes (AC-11)")
def indexar(
    incluir_fallidas: bool = Query(False, description="Reintentar también las que fallaron con la misma imagen"),
    db: Session = Depends(get_db),
    _: UsuarioORM = Depends(solo_administrador),
) -> IndexacionOut:
    return IndiceVisualServicio.indexar(db, incluir_fallidas)


@router.put("/indice/{id_producto}", response_model=PrendaIndiceOut, summary="Corregir a mano los atributos (AC-13)")
def corregir(
    id_producto: int,
    datos: AtributosVisualesIn,
    db: Session = Depends(get_db),
    _: UsuarioORM = Depends(solo_administrador),
) -> PrendaIndiceOut:
    return IndiceVisualServicio.corregir(db, id_producto, datos)
