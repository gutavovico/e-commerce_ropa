"""Router de CU-I05 · Lista de deseos (`/api/v1/lista-deseos`). Solo HTTP."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from sqlalchemy.orm import Session

from core.config import settings
from core.database import get_db
from core.deps import require_roles
from modules.autenticacion_seguridad.modelos import UsuarioORM

from .esquemas import AlertasGlobalOut, AlertasIn, DeseoIn, DeseoOut, ListaDeseosOut, RevisionOut
from .servicio import ListaDeseosServicio

router = APIRouter(prefix="/lista-deseos", tags=["CU-I05 Lista de deseos"])
cliente = require_roles(["cliente"])


@router.get("", response_model=ListaDeseosOut, summary="Mi lista de deseos (AC-3)")
def lista(db: Session = Depends(get_db), usuario: UsuarioORM = Depends(cliente)) -> ListaDeseosOut:
    return ListaDeseosServicio.lista(db, usuario)


@router.get("/ids", response_model=List[int], summary="Prendas de mi lista, para marcar el corazón")
def ids(db: Session = Depends(get_db), usuario: UsuarioORM = Depends(cliente)) -> List[int]:
    return ListaDeseosServicio.ids(db, usuario)


@router.patch("/alertas", response_model=AlertasGlobalOut, summary="Activar o desactivar todas las alertas (AC-6)")
def alertas_todas(
    datos: AlertasIn, db: Session = Depends(get_db), usuario: UsuarioORM = Depends(cliente)
) -> AlertasGlobalOut:
    return ListaDeseosServicio.alertas_todas(db, usuario, datos.alertas)


@router.post("/revisar-alertas", response_model=RevisionOut, summary="Tarea programada: revisar alertas (AC-9)")
def revisar_alertas(
    x_tareas_token: Optional[str] = Header(None, alias="X-Tareas-Token"),
    db: Session = Depends(get_db),
) -> RevisionOut:
    esperado = (settings.TAREAS_TOKEN or "").strip()
    if not esperado or x_tareas_token != esperado:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token de tareas programadas inválido o ausente.")
    return ListaDeseosServicio.revisar_todas(db)


@router.put("/{id_producto}", response_model=DeseoOut, summary="Añadir a mi lista o cambiar la talla (AC-1)")
def guardar(
    id_producto: int, datos: DeseoIn, db: Session = Depends(get_db), usuario: UsuarioORM = Depends(cliente)
) -> DeseoOut:
    return ListaDeseosServicio.guardar(db, usuario, id_producto, datos.id_talla)


@router.delete("/{id_producto}", status_code=status.HTTP_204_NO_CONTENT, summary="Quitar de mi lista (AC-2)")
def quitar(id_producto: int, db: Session = Depends(get_db), usuario: UsuarioORM = Depends(cliente)) -> Response:
    ListaDeseosServicio.quitar(db, usuario, id_producto)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{id_producto}/alertas", response_model=DeseoOut, summary="Alertas de una prenda (AC-6)")
def alertas(
    id_producto: int, datos: AlertasIn, db: Session = Depends(get_db), usuario: UsuarioORM = Depends(cliente)
) -> DeseoOut:
    return ListaDeseosServicio.alertas(db, usuario, id_producto, datos.alertas)
