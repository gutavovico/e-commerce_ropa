"""Router de CU-I02 · Asesor de talla inteligente (`/api/v1/asesor-talla`). Solo HTTP."""

from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import get_optional_current_user, require_roles
from modules.autenticacion_seguridad.modelos import UsuarioORM

from .esquemas import AsesorTallaOut, CalcePrendaOut, GuiaTallasIn, GuiaTallasOut
from .servicio import AsesorTallaServicio

router = APIRouter(prefix="/asesor-talla", tags=["CU-I02 Asesor de talla"])
solo_administrador = require_roles(["administrador"])


@router.get("/productos/{id_producto}", response_model=AsesorTallaOut, summary="Talla recomendada para una prenda")
def recomendar(
    id_producto: int,
    db: Session = Depends(get_db),
    usuario: Optional[UsuarioORM] = Depends(get_optional_current_user),
) -> AsesorTallaOut:
    # Solo un cliente recibe recomendación personal; visitante y empleado ven la guía (AC-7).
    id_cliente = usuario.id_usuario if usuario is not None and str(usuario.rol) == "cliente" else None
    return AsesorTallaServicio.recomendar(db, id_producto, id_cliente)


@router.get("/guias", response_model=List[GuiaTallasOut], summary="Guías de tallas de la empresa")
def listar_guias(db: Session = Depends(get_db), _: UsuarioORM = Depends(solo_administrador)) -> List[GuiaTallasOut]:
    return AsesorTallaServicio.listar_guias(db)


@router.put("/guias/{id_categoria}", response_model=GuiaTallasOut, summary="Guardar la guía de una categoría (AC-9)")
def guardar_guia(
    id_categoria: int,
    datos: GuiaTallasIn,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(solo_administrador),
) -> GuiaTallasOut:
    return AsesorTallaServicio.guardar_guia(db, id_categoria, datos, usuario.id_usuario)


@router.delete("/guias/{id_categoria}", status_code=status.HTTP_204_NO_CONTENT, summary="Borrar la guía de una categoría")
def borrar_guia(
    id_categoria: int,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(solo_administrador),
) -> None:
    AsesorTallaServicio.borrar_guia(db, id_categoria, usuario.id_usuario)


@router.get("/calce", response_model=List[CalcePrendaOut], summary="Prendas con cambios de talla (AC-10)")
def informe_calce(db: Session = Depends(get_db), _: UsuarioORM = Depends(solo_administrador)) -> List[CalcePrendaOut]:
    return AsesorTallaServicio.informe_calce(db)
