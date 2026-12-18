"""Servicios de CU-I02 · Asesor de talla inteligente (spec: `.specs/changes/CU-I02-asesor-talla/`)."""

from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from core.errors import NotFoundError, UnprocessableEntityError
from modules.seguridad.cu30_bitacora.servicio import ServicioBitacoraAuditoria

from . import motor
from .esquemas import (
    AsesorTallaOut,
    CalcePrendaOut,
    FilaGuiaOut,
    GuiaTallasIn,
    GuiaTallasOut,
    RecomendacionTallaOut,
)
from .repositorio import AsesorTallaRepositorio as Repo
from .repositorio import filas_motor

MEDIDAS = ("busto", "cintura", "cadera")


def _guia_out(id_categoria: int, nombre: str, filas) -> Optional[GuiaTallasOut]:
    if not filas:
        return None
    salida = []
    for orm, talla in filas:
        datos = {"id_talla": talla.id_talla, "codigo": talla.codigo}
        for medida in MEDIDAS:
            minimo, maximo = getattr(orm, f"{medida}_min"), getattr(orm, f"{medida}_max")
            datos[medida] = [int(minimo), int(maximo)] if minimo is not None else None
        salida.append(FilaGuiaOut(**datos))
    return GuiaTallasOut(id_categoria=id_categoria, categoria=nombre, filas=salida)


class AsesorTallaServicio:
    @staticmethod
    def _guia_de(db: Session, categoria) -> Tuple[Optional[int], str, list]:
        """Guía de la categoría o, si no tiene, la de su categoría padre."""
        filas = Repo.filas_guia(db, categoria.id_categoria)
        if filas:
            return categoria.id_categoria, categoria.nombre, filas
        if categoria.id_categoria_padre:
            padre = Repo.categoria(db, categoria.id_categoria_padre)
            if padre is not None:
                filas = Repo.filas_guia(db, padre.id_categoria)
                if filas:
                    return padre.id_categoria, padre.nombre, filas
        return None, categoria.nombre, []

    @staticmethod
    def recomendar(db: Session, id_producto: int, id_cliente: Optional[int]) -> AsesorTallaOut:
        """AC-1 a AC-8. `id_cliente` es `None` para visitantes y empleados (sin recomendación personal)."""
        encontrado = Repo.producto(db, id_producto)
        if encontrado is None:
            raise NotFoundError(f"La prenda #{id_producto} no existe o no está activa.", code="PRODUCTO_NO_ENCONTRADO")
        producto, categoria = encontrado

        id_guia, nombre_guia, filas = AsesorTallaServicio._guia_de(db, categoria)
        guia = _guia_out(id_guia, nombre_guia, filas) if id_guia is not None else None
        cambios = [c for _, _, c in Repo.cambios_de_talla(db, id_producto)]
        tipo_calce = motor.calce(cambios)[0]
        salida = AsesorTallaOut(guia=guia, calce=tipo_calce)

        tallas = Repo.tallas_activas(db, id_producto)
        if not motor.candidatas(tallas):
            salida.sin_recomendacion = "TALLA_UNICA"  # AC-8
            return salida
        if id_cliente is None:
            salida.sin_recomendacion = "SIN_SESION"  # AC-7
            return salida

        medidas, preferida = Repo.datos_cliente(db, id_cliente)
        rec = motor.recomendar(
            tallas_prenda=tallas,
            medidas=medidas,
            guia=filas_motor(filas),
            nombre_categoria=categoria.nombre,
            compras=Repo.compras_conservadas(db, id_cliente, categoria.id_categoria),
            talla_preferida=preferida,
            cambios_prenda=cambios,
        )
        if rec is None:
            salida.sin_recomendacion = "SIN_DATOS"  # AC-3
            return salida
        salida.recomendacion = RecomendacionTallaOut(
            id_talla=rec.talla.id_talla, codigo=rec.talla.codigo, confianza=rec.confianza, motivos=rec.motivos
        )
        return salida

    # --- Administrador (AC-9 a AC-11) ----------------------------------------------------------------

    @staticmethod
    def listar_guias(db: Session) -> List[GuiaTallasOut]:
        return [
            g for g in (
                _guia_out(c.id_categoria, c.nombre, Repo.filas_guia(db, c.id_categoria))
                for c in Repo.categorias_con_guia(db)
            ) if g is not None
        ]

    @staticmethod
    def guardar_guia(db: Session, id_categoria: int, datos: GuiaTallasIn, id_usuario: Optional[int] = None) -> GuiaTallasOut:
        categoria = Repo.categoria(db, id_categoria)
        if categoria is None:
            raise NotFoundError(f"La categoría #{id_categoria} no existe.", code="CATEGORIA_NO_ENCONTRADA")

        ids = [f.id_talla for f in datos.filas]
        if len(set(ids)) != len(ids):
            raise UnprocessableEntityError("Cada talla puede aparecer una sola vez en la guía.", code="GUIA_TALLA_REPETIDA")
        tallas = Repo.tallas_por_id(db, ids)
        faltan = [i for i in ids if i not in tallas]
        if faltan:
            raise UnprocessableEntityError(f"Tallas inexistentes: {faltan}.", code="GUIA_TALLA_INEXISTENTE")
        AsesorTallaServicio._validar_solapes(datos, tallas)

        Repo.reemplazar_guia(db, id_categoria, [f.model_dump() for f in datos.filas])
        ServicioBitacoraAuditoria.registrar_evento_seguro(
            id_usuario=id_usuario,
            accion="GUIA_TALLAS_GUARDADA",
            tabla_modulo="catalogo.guia_tallas",
            payload_nuevo={"id_categoria": id_categoria, "tallas": len(ids)},
            db=db,
        )
        salida = _guia_out(id_categoria, categoria.nombre, Repo.filas_guia(db, id_categoria))
        db.commit()
        return salida

    @staticmethod
    def _validar_solapes(datos: GuiaTallasIn, tallas: Dict[int, motor.Talla]) -> None:
        """AC-9: para cada medida, los rangos de tallas distintas no se tocan."""
        for medida in MEDIDAS:
            rangos = sorted(
                (getattr(f, f"{medida}_min"), getattr(f, f"{medida}_max"), tallas[f.id_talla].codigo)
                for f in datos.filas if getattr(f, f"{medida}_min") is not None
            )
            for (min_a, max_a, talla_a), (min_b, _, talla_b) in zip(rangos, rangos[1:]):
                if min_b <= max_a:
                    raise UnprocessableEntityError(
                        f"Los rangos de {medida} de las tallas {talla_a} y {talla_b} se solapan.",
                        code="GUIA_RANGOS_SOLAPADOS",
                    )

    @staticmethod
    def borrar_guia(db: Session, id_categoria: int, id_usuario: Optional[int] = None) -> None:
        if Repo.borrar_guia(db, id_categoria) == 0:
            raise NotFoundError("Esa categoría no tiene guía de tallas.", code="GUIA_NO_ENCONTRADA")
        ServicioBitacoraAuditoria.registrar_evento_seguro(
            id_usuario=id_usuario,
            accion="GUIA_TALLAS_BORRADA",
            tabla_modulo="catalogo.guia_tallas",
            payload_nuevo={"id_categoria": id_categoria},
            db=db,
        )
        db.commit()

    @staticmethod
    def informe_calce(db: Session) -> List[CalcePrendaOut]:
        """AC-10: prendas con cambios de talla, de más a menos cambios."""
        agrupados: Dict[int, List[motor.CambioTalla]] = defaultdict(list)
        nombres: Dict[int, str] = {}
        for id_producto, nombre, cambio in Repo.cambios_de_talla(db):
            agrupados[id_producto].append(cambio)
            nombres[id_producto] = nombre
        salida = []
        for id_producto, cambios in agrupados.items():
            tipo, a_mayor, a_menor = motor.calce(cambios)
            salida.append(CalcePrendaOut(
                id_producto=id_producto, nombre=nombres[id_producto], cambios=a_mayor + a_menor,
                a_mayor=a_mayor, a_menor=a_menor, calce=tipo,
            ))
        return sorted(salida, key=lambda c: (-c.cambios, c.id_producto))
