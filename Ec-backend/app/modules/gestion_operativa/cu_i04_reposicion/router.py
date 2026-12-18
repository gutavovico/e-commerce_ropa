"""Router de CU-I04 · Reposición inteligente (`/api/v1/reposicion`). Solo HTTP."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from core.database import get_db
from core.deps import require_roles
from modules.autenticacion_seguridad.modelos import UsuarioORM
from modules.gestion_operativa.cu24_inventario_stock.esquemas import ComprobanteTransferenciaOut

from .esquemas import AprobarTransferenciaIn, ReposicionResultadoOut
from .servicio import ReposicionServicio

router = APIRouter(prefix="/reposicion", tags=["CU-I04 Reposición"])
personal = require_roles(["administrador", "encargado_sucursal"])

Ventana = Query(30, ge=7, le=90, description="Días de ventas considerados")
Objetivo = Query(14, ge=7, le=60, description="Días de cobertura objetivo")
Sucursal = Query(None, gt=0)


@router.get("", response_model=ReposicionResultadoOut, summary="Reposición y transferencias sugeridas")
def sugerencias(
    ventana: int = Ventana,
    objetivo: int = Objetivo,
    id_sucursal: Optional[int] = Sucursal,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(personal),
) -> ReposicionResultadoOut:
    return ReposicionServicio.calcular(db, usuario, ventana, objetivo, id_sucursal)


@router.post("/transferencias", response_model=ComprobanteTransferenciaOut, summary="Aprobar una transferencia")
def aprobar(
    datos: AprobarTransferenciaIn,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(personal),
) -> ComprobanteTransferenciaOut:
    return ReposicionServicio.aprobar(db, usuario, datos)


@router.get("/csv", summary="Exportar la reposición sugerida")
def exportar(
    ventana: int = Ventana,
    objetivo: int = Objetivo,
    id_sucursal: Optional[int] = Sucursal,
    db: Session = Depends(get_db),
    usuario: UsuarioORM = Depends(personal),
) -> Response:
    contenido = ReposicionServicio.csv(db, usuario, ventana, objetivo, id_sucursal)
    return Response(
        content="﻿" + contenido,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="reposicion_{ventana}d.csv"'},
    )
