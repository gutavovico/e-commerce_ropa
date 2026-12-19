"""Router de CU-I06: panel de salud de empresas (solo super administrador, modo plataforma)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from modules.autenticacion_seguridad.modelos import UsuarioORM
from modules.plataforma.dependencias import exigir_super_administrador

from .esquemas import DetalleSaludOut, PanelSaludOut
from .servicio import SaludEmpresasServicio

router = APIRouter(prefix="/salud", tags=["Plataforma - Salud de empresas (CU-I06)"])


@router.get("", response_model=PanelSaludOut, summary="Salud de todas las empresas de la plataforma")
def panel_salud(
    db: Session = Depends(get_db),
    _usuario: UsuarioORM = Depends(exigir_super_administrador),
) -> PanelSaludOut:
    return SaludEmpresasServicio.panel(db)


@router.get("/{id_tenant}", response_model=DetalleSaludOut, summary="Señales y evolución de una empresa")
def detalle_salud(
    id_tenant: int,
    db: Session = Depends(get_db),
    _usuario: UsuarioORM = Depends(exigir_super_administrador),
) -> DetalleSaludOut:
    return SaludEmpresasServicio.detalle(db, id_tenant)
