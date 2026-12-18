"""Servicios de CU-I03 · Armado de outfits (spec: `.specs/changes/CU-I03-outfits/`)."""

from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from core.errors import ConflictError, NotFoundError, UnprocessableEntityError
from modules.catalogo.cu_i02_asesor_talla.servicio import AsesorTallaServicio
from modules.catalogo.modelos import CategoriaORM, LookORM, LookPrendaORM
from modules.plataforma.cu11_parametros_empresa.servicio import ParametrosEmpresaServicio
from modules.seguridad.cu30_bitacora.servicio import ServicioBitacoraAuditoria

from . import motor
from .esquemas import (
    CategoriaRolOut,
    LookCuradoIn,
    LookCuradoOut,
    LookOut,
    LooksOut,
    PrendaCuradaOut,
    PrendaLookOut,
    RolCategoriaIn,
    VarianteLookOut,
)
from .repositorio import OutfitsRepositorio as Repo


def _roles_efectivos(categorias: List[CategoriaORM]) -> Dict[int, Optional[str]]:
    """O1: rol propio o heredado del padre."""
    por_id = {c.id_categoria: c for c in categorias}
    return {
        c.id_categoria: motor.rol_efectivo(
            c.rol_outfit, por_id[c.id_categoria_padre].rol_outfit if c.id_categoria_padre in por_id else None
        )
        for c in categorias
    }


class OutfitsServicio:
    @staticmethod
    def looks_de(db: Session, id_producto: int, id_cliente: Optional[int]) -> LooksOut:
        """AC-1 a AC-4 y AC-7. `id_cliente` es `None` para visitantes y empleados (sin talla recomendada)."""
        productos = {p.id_producto: p for p in Repo.productos_activos(db)}
        vista_orm = productos.get(id_producto)
        if vista_orm is None:
            raise NotFoundError(f"La prenda #{id_producto} no existe o no está activa.", code="PRODUCTO_NO_ENCONTRADO")

        roles = _roles_efectivos(Repo.categorias(db))
        rol_vista = roles.get(vista_orm.id_categoria)
        if rol_vista is None:
            return LooksOut(looks=[])  # AC-4: la categoría no tiene rol

        con_rol = [p for p in productos.values() if roles.get(p.id_categoria)]
        con_stock = Repo.con_stock(db, [p.id_producto for p in con_rol])
        atributos = Repo.atributos_vigentes(db)

        def prenda(p) -> motor.Prenda:
            color, estampado = atributos.get(p.id_producto, (None, None))
            return motor.Prenda(p.id_producto, roles[p.id_categoria], p.id_coleccion, color, estampado)

        vista = prenda(vista_orm)
        candidatas = [prenda(p) for p in con_rol if p.id_producto in con_stock and p.id_producto != id_producto]
        compras = Repo.compras_conjuntas(db, [vista.id_producto] + [c.id_producto for c in candidatas])

        # O6: looks curados activos que contienen la vista y cuyas demás prendas siguen activas y con stock
        curados = []
        for look in Repo.looks(db, solo_activos=True):
            ids = [lp.id_producto for lp in look.prendas]
            otras = [i for i in ids if i != id_producto]
            if id_producto in ids and all(i in productos and i in con_stock for i in otras):
                curados.append(motor.LookPropuesto([id_producto] + otras, curado=True, id_look=look.id_look,
                                                   nombre=look.nombre))

        propuestos = motor.generar_looks(vista, candidatas, compras, curados)
        if not propuestos:
            return LooksOut(looks=[])

        ids_usados = sorted({i for l in propuestos for i in l.prendas})
        variantes = Repo.variantes(db, ids_usados)
        disponibles = Repo.variantes_con_stock(db, [v[0] for vs in variantes.values() for v in vs])
        recomendadas: Dict[int, Optional[int]] = {}
        if id_cliente is not None:
            for i in ids_usados:
                rec = AsesorTallaServicio.recomendar(db, i, id_cliente).recomendacion
                recomendadas[i] = rec.id_talla if rec else None
        moneda = ParametrosEmpresaServicio.moneda(db)

        salida = []
        for look in propuestos:
            prendas_out = []
            for i in look.prendas:
                p = productos[i]
                prendas_out.append(PrendaLookOut(
                    id_producto=i,
                    nombre=p.nombre,
                    precio=p.precio_base,
                    imagen_url=p.imagen_url,
                    rol=roles[p.id_categoria],
                    variantes=[
                        VarianteLookOut(id_variante=v, id_talla=t, talla=codigo, color=color, disponible=v in disponibles)
                        for v, t, codigo, color in variantes.get(i, [])
                    ],
                    id_talla_recomendada=recomendadas.get(i),
                ))
            salida.append(LookOut(
                id_look=look.id_look,
                curado=look.curado,
                nombre=look.nombre,
                motivos=look.motivos,
                total=sum((p.precio for p in prendas_out), Decimal("0")),
                moneda=moneda,
                prendas=prendas_out,
            ))
        return LooksOut(looks=salida)

    # --- Administración (AC-8 a AC-10) ---------------------------------------------------------------

    @staticmethod
    def categorias(db: Session) -> List[CategoriaRolOut]:
        cats = Repo.categorias(db)
        roles = _roles_efectivos(cats)
        return [
            CategoriaRolOut(id_categoria=c.id_categoria, nombre=c.nombre, id_categoria_padre=c.id_categoria_padre,
                            rol_outfit=c.rol_outfit, rol_efectivo=roles[c.id_categoria])
            for c in cats
        ]

    @staticmethod
    def cambiar_rol(db: Session, id_categoria: int, datos: RolCategoriaIn, id_usuario: Optional[int]) -> CategoriaRolOut:
        cat = Repo.categoria(db, id_categoria)
        if cat is None:
            raise NotFoundError(f"La categoría #{id_categoria} no existe.", code="CATEGORIA_NO_ENCONTRADA")
        cat.rol_outfit = datos.rol_outfit
        db.flush()
        ServicioBitacoraAuditoria.registrar_evento_seguro(
            id_usuario=id_usuario, accion="ROL_CATEGORIA_CAMBIADO", tabla_modulo="catalogo.outfits",
            payload_nuevo={"id_categoria": id_categoria, "rol_outfit": datos.rol_outfit}, db=db,
        )
        db.commit()
        return next(c for c in OutfitsServicio.categorias(db) if c.id_categoria == id_categoria)

    @staticmethod
    def _salida_look(db: Session, look: LookORM) -> LookCuradoOut:
        roles = _roles_efectivos(Repo.categorias(db))
        productos = {p.id_producto: p for p in Repo.productos_activos(db, [lp.id_producto for lp in look.prendas])}
        return LookCuradoOut(
            id_look=look.id_look,
            nombre=look.nombre,
            activo=look.activo,
            prendas=[
                PrendaCuradaOut(
                    id_producto=lp.id_producto,
                    nombre=productos[lp.id_producto].nombre if lp.id_producto in productos else "(prenda inactiva)",
                    rol=roles.get(productos[lp.id_producto].id_categoria) if lp.id_producto in productos else None,
                )
                for lp in look.prendas
            ],
        )

    @staticmethod
    def listar_looks(db: Session) -> List[LookCuradoOut]:
        return [OutfitsServicio._salida_look(db, l) for l in Repo.looks(db)]

    @staticmethod
    def _validar(db: Session, datos: LookCuradoIn, id_look: Optional[int] = None) -> None:
        ids = datos.ids_producto
        if len(set(ids)) != len(ids):
            raise UnprocessableEntityError("Una prenda no puede repetirse en el look.", code="LOOK_INVALIDO")
        productos = {p.id_producto: p for p in Repo.productos_activos(db, ids)}  # RLS: solo de la empresa
        if len(productos) != len(ids):
            raise UnprocessableEntityError(
                "Todas las prendas deben existir, estar activas y ser de esta tienda.", code="LOOK_INVALIDO"
            )
        roles = _roles_efectivos(Repo.categorias(db))
        if not motor.look_curado_valido([roles.get(productos[i].id_categoria) for i in ids]):
            raise UnprocessableEntityError(
                "El look necesita una parte de arriba y una de abajo, o una pieza completa, más abrigo o accesorio "
                "opcionales; cada prenda con un rol distinto (asígnalo a su categoría).",
                code="LOOK_INVALIDO",
            )
        otro = Repo.look_por_nombre(db, datos.nombre.strip())
        if otro is not None and otro.id_look != id_look:
            raise ConflictError("Ya existe un look con ese nombre.", code="LOOK_NOMBRE_DUPLICADO")

    @staticmethod
    def guardar_look(db: Session, datos: LookCuradoIn, id_usuario: Optional[int], id_look: Optional[int] = None) -> LookCuradoOut:
        OutfitsServicio._validar(db, datos, id_look)
        if id_look is None:
            look = LookORM(nombre=datos.nombre.strip(), activo=datos.activo)
            db.add(look)
        else:
            look = Repo.look(db, id_look)
            if look is None:
                raise NotFoundError(f"El look #{id_look} no existe.", code="LOOK_NO_ENCONTRADO")
            look.nombre, look.activo = datos.nombre.strip(), datos.activo
            look.prendas.clear()
            db.flush()
        look.prendas.extend(LookPrendaORM(id_producto=i) for i in datos.ids_producto)
        db.flush()
        ServicioBitacoraAuditoria.registrar_evento_seguro(
            id_usuario=id_usuario, accion="LOOK_GUARDADO", tabla_modulo="catalogo.outfits",
            payload_nuevo={"id_look": look.id_look, "prendas": len(datos.ids_producto)}, db=db,
        )
        salida = OutfitsServicio._salida_look(db, look)
        db.commit()
        return salida

    @staticmethod
    def borrar_look(db: Session, id_look: int, id_usuario: Optional[int]) -> None:
        look = Repo.look(db, id_look)
        if look is None:
            raise NotFoundError(f"El look #{id_look} no existe.", code="LOOK_NO_ENCONTRADO")
        db.delete(look)
        ServicioBitacoraAuditoria.registrar_evento_seguro(
            id_usuario=id_usuario, accion="LOOK_BORRADO", tabla_modulo="catalogo.outfits",
            payload_nuevo={"id_look": id_look}, db=db,
        )
        db.commit()
