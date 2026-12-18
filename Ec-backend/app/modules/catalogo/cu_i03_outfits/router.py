"""Router de CU-I03 · Armado de outfits (`/api/v1/outfits`). Solo HTTP."""

from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import get_optional_current_user, require_roles
from modules.autenticacion_seguridad.modelos import UsuarioORM

from .esquemas import CategoriaRolOut, LookCuradoIn, LookCuradoOut, LooksOut, RolCategoriaIn
from .servicio import OutfitsServicio

router = APIRouter(prefix="/outfits", tags=["CU-I03 Outfits"])
solo_administrador = require_roles(["administrador"])


@router.get("/productos/{id_producto}", response_model=LooksOut, summary="Looks que completan una prenda (AC-1)")
def looks_de(
    id_producto: int,
    db: Session = Depends(get_db),
    usuario: Optional[UsuarioORM] = Depends(get_optional_current_user),
) -> LooksOut:
    id_cliente = usuario.id_usuario if usuario is not None and str(usuario.rol) == "cliente" else None
    return OutfitsServicio.looks_de(db, id_producto, id_cliente)


@router.get("/admin/categorias", response_model=List[CategoriaRolOut], summary="Categorías y su rol en un look")
def categorias(db: Session = Depends(get_db), _: UsuarioORM = Depends(solo_administrador)) -> List[CategoriaRolOut]:
    return OutfitsServicio.categorias(db)


@router.put("/admin/categorias/{id_categoria}/rol", response_model=CategoriaRolOut, summary="Asignar el rol (AC-8)")
def cambiar_rol(
    id_categoria: int,
    datos: RolCategoriaIn,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(solo_administrador),
) -> CategoriaRolOut:
    return OutfitsServicio.cambiar_rol(db, id_categoria, datos, usuario.id_usuario)


@router.get("/admin/looks", response_model=List[LookCuradoOut], summary="Looks curados")
def listar_looks(db: Session = Depends(get_db), _: UsuarioORM = Depends(solo_administrador)) -> List[LookCuradoOut]:
    return OutfitsServicio.listar_looks(db)


@router.post("/admin/looks", response_model=LookCuradoOut, status_code=status.HTTP_201_CREATED,
             summary="Crear un look curado (AC-9)")
def crear_look(
    datos: LookCuradoIn,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(solo_administrador),
) -> LookCuradoOut:
    return OutfitsServicio.guardar_look(db, datos, usuario.id_usuario)


@router.put("/admin/looks/{id_look}", response_model=LookCuradoOut, summary="Editar un look curado (AC-9)")
def editar_look(
    id_look: int,
    datos: LookCuradoIn,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(solo_administrador),
) -> LookCuradoOut:
    return OutfitsServicio.guardar_look(db, datos, usuario.id_usuario, id_look)


@router.delete("/admin/looks/{id_look}", status_code=status.HTTP_204_NO_CONTENT, summary="Borrar un look curado")
def borrar_look(
    id_look: int,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(solo_administrador),
) -> None:
    OutfitsServicio.borrar_look(db, id_look, usuario.id_usuario)
