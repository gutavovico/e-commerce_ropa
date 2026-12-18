"""Servicio de CU-I04: sugerencias de reposición y aprobación de transferencias."""

import csv
import io
from dataclasses import replace
from decimal import Decimal
from typing import List, Optional

from sqlalchemy.orm import Session

from core.errors import AuthorizationError
from modules.autenticacion_seguridad.modelos import UsuarioORM
from modules.gestion_operativa.cu24_inventario_stock.esquemas import (
    ComprobanteTransferenciaOut,
    TransferenciaInterSucursalIn,
)
from modules.gestion_operativa.cu24_inventario_stock.servicio import ServicioGestionInventario
from modules.plataforma.servicio_sucursales_empleado import SucursalesEmpleadoServicio
from modules.seguridad.cu30_bitacora.servicio import ServicioBitacoraAuditoria

from . import motor
from .esquemas import (
    AprobarTransferenciaIn,
    PrediccionMlOut,
    ReposicionOut,
    ReposicionResultadoOut,
    TransferenciaSugeridaOut,
)
from .repositorio import FilaInventario, ReposicionRepositorio as Repo

MOTIVO_TRANSFERENCIA = "Reposición sugerida (CU-I04)"


def _dias(valor: Optional[Decimal]) -> str:
    return "sin movimiento" if valor is None else f"{valor.normalize():f} días de cobertura"


def _motivo(t: motor.Transferencia, objetivo: int) -> str:
    o, d = t.origen, t.destino
    return (
        f"Origen: {o.disponible} uds, mínimo {o.stock_minimo}, {o.vendidas} vendidas ({_dias(t.cobertura_origen)}). "
        f"Destino: {d.disponible} uds, mínimo {d.stock_minimo}, {d.vendidas} vendidas ({_dias(t.cobertura_destino)}); "
        f"objetivo {objetivo} días."
    )


class ReposicionServicio:
    @staticmethod
    def _alcance(usuario: UsuarioORM, id_sucursal: Optional[int]) -> Optional[frozenset]:
        """Sucursales visibles: `None` = todas. Un encargado no puede pedir una sucursal ajena (R7)."""
        autorizadas = SucursalesEmpleadoServicio.autorizadas(usuario)
        if id_sucursal is not None:
            if autorizadas is not None and id_sucursal not in autorizadas:
                raise AuthorizationError(
                    "No tiene acceso a esa sucursal.", code="SUCURSAL_NO_AUTORIZADA"
                )
            return frozenset({id_sucursal})
        return autorizadas

    @staticmethod
    def calcular(
        db: Session, usuario: UsuarioORM, ventana: int, objetivo: int, id_sucursal: Optional[int] = None
    ) -> ReposicionResultadoOut:
        alcance = ReposicionServicio._alcance(usuario, id_sucursal)
        autorizadas = SucursalesEmpleadoServicio.autorizadas(usuario)
        inventario = Repo.inventario(db)
        vendidas = Repo.vendidas(db, ventana)
        predicciones = Repo.predicciones(db)

        # Una prenda en una sucursal puede tener filas de varias temporadas (la clave real incluye la
        # temporada): el riesgo se mide con su suma. La transferencia sale de la fila con más stock, y no
        # puede ceder más de lo que esa fila tiene por encima de su propio mínimo (lo exige CU24).
        grupos: dict[tuple[int, int], list[FilaInventario]] = {}
        for f in inventario:
            grupos.setdefault((f.id_sucursal, f.id_variante), []).append(f)
        datos: dict[motor.FilaStock, FilaInventario] = {}
        for (suc, var), filas in grupos.items():
            principal = max(filas, key=lambda f: (f.disponible, -f.id_temporada))
            fila = motor.FilaStock(
                suc, var, principal.id_temporada,
                sum(f.disponible for f in filas),
                max(f.stock_minimo for f in filas),
                vendidas.get((suc, var), 0),
                cedible=principal.disponible - principal.stock_minimo,
            )
            datos[fila] = replace(principal, disponible=fila.disponible, stock_minimo=fila.stock_minimo)
        # Se calcula con todas las sucursales de la empresa (un excedente ajeno puede cubrir
        # el déficit del encargado) y luego se filtra lo visible.
        resultado = motor.calcular(list(datos), ventana, objetivo)

        def visible(*ids: int) -> bool:
            return alcance is None or any(i in alcance for i in ids)

        reposicion: List[ReposicionOut] = []
        for r in resultado.reposicion:
            if not visible(r.fila.id_sucursal):
                continue
            f = datos[r.fila]
            pred = predicciones.get((f.id_sucursal, f.id_producto))
            reposicion.append(ReposicionOut(
                id_sucursal=f.id_sucursal, sucursal=f.sucursal, id_variante=f.id_variante, sku=f.sku,
                producto=f.producto, talla=f.talla, color=f.color, id_temporada=f.id_temporada,
                disponible=f.disponible, stock_minimo=f.stock_minimo, vendidas=r.fila.vendidas,
                ventas_diarias=r.ventas_diarias, cobertura_dias=r.cobertura_dias, sugerido=r.sugerido,
                prediccion_ml=PrediccionMlOut(demanda_esperada=pred[0], periodo=pred[1]) if pred else None,
            ))

        transferencias: List[TransferenciaSugeridaOut] = []
        for t in resultado.transferencias:
            if not visible(t.origen.id_sucursal, t.destino.id_sucursal):
                continue
            o, d = datos[t.origen], datos[t.destino]
            transferencias.append(TransferenciaSugeridaOut(
                id_sucursal_origen=o.id_sucursal, origen=o.sucursal,
                id_sucursal_destino=d.id_sucursal, destino=d.sucursal,
                id_variante=o.id_variante, sku=o.sku, producto=o.producto, talla=o.talla, color=o.color,
                id_temporada=o.id_temporada, cantidad=t.cantidad, motivo=_motivo(t, objetivo),
                puede_aprobar=autorizadas is None or o.id_sucursal in autorizadas,
            ))
        return ReposicionResultadoOut(
            ventana=ventana, objetivo=objetivo, reposicion=reposicion, transferencias=transferencias
        )

    @staticmethod
    def aprobar(db: Session, usuario: UsuarioORM, datos: AprobarTransferenciaIn) -> ComprobanteTransferenciaOut:
        """Mueve el stock con CU24, sin dejar el origen bajo su mínimo (R5, AC-4/AC-5)."""
        payload = TransferenciaInterSucursalIn(
            id_sucursal_origen=datos.id_sucursal_origen,
            id_sucursal_destino=datos.id_sucursal_destino,
            id_variante=datos.id_variante,
            id_temporada=datos.id_temporada,
            cantidad=datos.cantidad,
            motivo=MOTIVO_TRANSFERENCIA,
        )
        comprobante = ServicioGestionInventario().transferir_mercaderia(
            db, payload, usuario, respetar_minimo=True, confirmar=False
        )
        ServicioBitacoraAuditoria.registrar_evento_seguro(
            id_usuario=usuario.id_usuario, accion="TRANSFERENCIA_SUGERIDA_APROBADA",
            tabla_modulo="gestion_operativa.reposicion", payload_nuevo=datos.model_dump(), db=db,
        )
        db.commit()
        return comprobante

    @staticmethod
    def csv(
        db: Session, usuario: UsuarioORM, ventana: int, objetivo: int, id_sucursal: Optional[int] = None
    ) -> str:
        res = ReposicionServicio.calcular(db, usuario, ventana, objetivo, id_sucursal)
        salida = io.StringIO()
        # «;»: Excel con configuración regional en español separa columnas con punto y coma.
        w = csv.writer(salida, delimiter=";")
        w.writerow([
            "sucursal", "sku", "producto", "talla", "color", "disponible", "stock_minimo",
            f"vendidas_{ventana}_dias", "ventas_diarias", "cobertura_dias", "sugerido",
        ])
        for r in res.reposicion:
            w.writerow([
                r.sucursal, r.sku, r.producto, r.talla or "", r.color or "", r.disponible, r.stock_minimo,
                r.vendidas, r.ventas_diarias, "sin movimiento" if r.cobertura_dias is None else r.cobertura_dias,
                r.sugerido,
            ])
        return salida.getvalue()
