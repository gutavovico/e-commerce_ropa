"""Servicio de CU-I05: lista de deseos del cliente y revisión periódica de alertas."""

import logging
from zoneinfo import ZoneInfo
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, List

from sqlalchemy.orm import Session

from core.errors import NotFoundError, UnprocessableEntityError
from core.moneda import formatear_importe
from core.tiempo import ZONA_EMPRESA
from modules.autenticacion_seguridad.modelos import UsuarioORM
from modules.catalogo.cu07_detalle_producto.repositorio import ProductoDetalleRepositorio
from modules.catalogo.modelos import ListaDeseoORM, ProductoORM
from modules.plataforma.cu11_parametros_empresa.servicio import ParametrosEmpresaServicio
from modules.plataforma.servicio_tenants import TenantServicio

from . import motor
from .esquemas import AlertasGlobalOut, DeseoOut, ListaDeseosOut, RevisionOut
from .repositorio import ListaDeseosRepositorio as Repo

log = logging.getLogger(__name__)
CENTAVOS = Decimal("0.01")


def precio_vigente(db: Session, producto: ProductoORM) -> Decimal:
    """Precio base menos la promoción activa de mayor porcentaje: la misma regla que el detalle (CU07)."""
    base = Decimal(producto.precio_base)
    promocion = ProductoDetalleRepositorio.obtener_promocion_activa(db, producto.id_producto)
    pct = getattr(promocion, "porcentaje_descuento", None) if promocion else None
    if pct is not None and Decimal(pct) > 0:
        descuento = (base * Decimal(int(pct)) / Decimal(100)).quantize(CENTAVOS, rounding=ROUND_HALF_UP)
        return (base - descuento).quantize(CENTAVOS, rounding=ROUND_HALF_UP)
    return base.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def _mensaje_promocion(nombre_prenda: str, promo, moneda: str) -> str:
    """«Vestido X tiene un 20 % de descuento hasta el 31/12/2026 con el cupón ABC al pagar.» Todo sale de la promoción."""
    valor = Decimal(promo["valor_descuento"])
    if (promo["tipo_descuento"] or "porcentaje") == "porcentaje":
        descuento = f"un {valor.normalize():f} % de descuento"
    else:
        descuento = f"{formatear_importe(valor, moneda)} de descuento"
    fin = promo["fecha_fin"]
    hasta = fin.astimezone(ZoneInfo(ZONA_EMPRESA)).strftime("%d/%m/%Y") if hasattr(fin, "astimezone") else str(fin)
    return (f"«{nombre_prenda}» tiene {descuento} hasta el {hasta} "
            f"con el cupón {promo['codigo_cupon'].strip().upper()} al pagar.")


class ListaDeseosServicio:
    @staticmethod
    def _cliente(db: Session, usuario: UsuarioORM) -> int:
        TenantServicio.exigir_cliente_en_tenant(db, usuario)  # 403 CLIENTE_NO_REGISTRADO
        return usuario.id_usuario

    @staticmethod
    def _salida(db: Session, filas: List[ListaDeseoORM]) -> List[DeseoOut]:
        productos = Repo.productos(db, [f.id_producto for f in filas])
        tallas = Repo.tallas(db, [f.id_talla for f in filas])
        stock = Repo.stock_por_talla(db, list(productos))
        moneda = ParametrosEmpresaServicio.moneda(db)
        salida = []
        for f in filas:
            p = productos.get(f.id_producto)
            if p is None or not p.activo:
                continue  # prenda archivada: no se muestra
            salida.append(DeseoOut(
                id_producto=p.id_producto, nombre=p.nombre, imagen_url=p.imagen_url,
                id_talla=f.id_talla, talla=tallas.get(f.id_talla) if f.id_talla else None,
                precio_referencia=f.precio_referencia, precio_actual=precio_vigente(db, p), moneda=moneda,
                con_stock=motor.hay_stock(stock.get(p.id_producto, {}), f.id_talla),
                alertas=f.alertas, creado_en=f.creado_en,
            ))
        return salida

    @staticmethod
    def lista(db: Session, usuario: UsuarioORM) -> ListaDeseosOut:
        id_cliente = ListaDeseosServicio._cliente(db, usuario)
        filas = Repo.de_cliente(db, id_cliente)
        return ListaDeseosOut(
            alertas_activas=not filas or any(f.alertas for f in filas),
            items=ListaDeseosServicio._salida(db, filas),
        )

    @staticmethod
    def ids(db: Session, usuario: UsuarioORM) -> List[int]:
        id_cliente = ListaDeseosServicio._cliente(db, usuario)
        return [f.id_producto for f in Repo.de_cliente(db, id_cliente)]

    @staticmethod
    def guardar(db: Session, usuario: UsuarioORM, id_producto: int, id_talla: int | None) -> DeseoOut:
        """Añade la prenda (o cambia su talla). Guarda el precio y el stock de ahora: no se avisa de lo ya cierto."""
        id_cliente = ListaDeseosServicio._cliente(db, usuario)
        producto = Repo.productos(db, [id_producto]).get(id_producto)
        if producto is None or not producto.activo:
            raise NotFoundError(f"La prenda #{id_producto} no existe.", code="PRODUCTO_NO_ENCONTRADO")
        if id_talla is not None and id_talla not in Repo.tallas_de_producto(db, id_producto):
            raise UnprocessableEntityError("Esa talla no existe para esta prenda.", code="TALLA_NO_DISPONIBLE")

        precio = precio_vigente(db, producto)
        con_stock = motor.hay_stock(Repo.stock_por_talla(db, [id_producto])[id_producto], id_talla)
        fila = Repo.elemento(db, id_cliente, id_producto)
        if fila is None:
            fila = ListaDeseoORM(
                id_cliente=id_cliente, id_producto=id_producto, id_talla=id_talla, alertas=True,
                precio_referencia=precio, precio_observado=precio, con_stock=con_stock,
            )
            db.add(fila)
        else:
            fila.id_talla = id_talla
            fila.con_stock = con_stock  # otra talla: su estado actual es el punto de partida
        db.commit()
        db.refresh(fila)
        return ListaDeseosServicio._salida(db, [fila])[0]

    @staticmethod
    def quitar(db: Session, usuario: UsuarioORM, id_producto: int) -> None:
        id_cliente = ListaDeseosServicio._cliente(db, usuario)
        Repo.quitar(db, id_cliente, id_producto)
        db.commit()

    @staticmethod
    def alertas(db: Session, usuario: UsuarioORM, id_producto: int, activar: bool) -> DeseoOut:
        id_cliente = ListaDeseosServicio._cliente(db, usuario)
        fila = Repo.elemento(db, id_cliente, id_producto)
        if fila is None:
            raise NotFoundError("Esa prenda no está en tu lista de deseos.", code="DESEO_NO_ENCONTRADO")
        fila.alertas = activar
        db.commit()
        db.refresh(fila)
        return ListaDeseosServicio._salida(db, [fila])[0]

    @staticmethod
    def alertas_todas(db: Session, usuario: UsuarioORM, activar: bool) -> AlertasGlobalOut:
        id_cliente = ListaDeseosServicio._cliente(db, usuario)
        filas = Repo.de_cliente(db, id_cliente)
        for f in filas:
            f.alertas = activar
        db.commit()
        return AlertasGlobalOut(alertas_activas=activar if filas else True)

    # --- Revisión periódica ------------------------------------------------------------------------

    @staticmethod
    def revisar_empresa(db: Session) -> Dict[str, int]:
        """Revisa la lista de la empresa del contexto y deja los avisos (bandeja + push tras el commit)."""
        from modules.sincronizacion.avisos_cliente.servicio import AvisosServicio

        filas = Repo.todos(db)
        conteo = {"revisados": 0, "avisos_stock": 0, "avisos_precio": 0, "avisos_promocion": 0}
        if not filas:
            return conteo
        promos_filas = {r["id_promocion"]: r for r in Repo.promociones_con_cupon(db)}
        promos = [motor.Promocion(r["id_promocion"], r["alcance"], r["id_categoria"], r["id_producto"])
                  for r in promos_filas.values()]
        padres = Repo.categorias_padre(db) if promos else {}
        productos = Repo.productos(db, sorted({f.id_producto for f in filas}))
        stock = Repo.stock_por_talla(db, list(productos))
        precios = {i: precio_vigente(db, p) for i, p in productos.items() if p.activo}
        moneda = ParametrosEmpresaServicio.moneda(db)

        for f in filas:
            p = productos.get(f.id_producto)
            if p is None or not p.activo:
                continue
            conteo["revisados"] += 1
            d = motor.decidir(
                motor.Estado(f.con_stock, Decimal(f.precio_observado)),
                motor.Estado(motor.hay_stock(stock.get(p.id_producto, {}), f.id_talla), precios[p.id_producto]),
                f.alertas,
            )
            if d.avisar_stock:
                AvisosServicio.crear(
                    db, id_cliente=f.id_cliente, tipo="deseo_stock",
                    titulo="Volvió a tu lista de deseos",
                    mensaje=f"«{p.nombre}» vuelve a estar disponible" + (" en tu talla." if f.id_talla else "."),
                )
                conteo["avisos_stock"] += 1
            if d.avisar_precio:
                AvisosServicio.crear(
                    db, id_cliente=f.id_cliente, tipo="deseo_precio",
                    titulo="Bajó de precio",
                    mensaje=(f"«{p.nombre}» bajó de {formatear_importe(d.precio_anterior, moneda)} "
                             f"a {formatear_importe(d.nuevo.precio, moneda)}."),
                )
                conteo["avisos_precio"] += 1
            if f.alertas and promos:
                nuevas = motor.promociones_nuevas(
                    motor.promociones_aplicables(promos, p.id_producto, p.id_categoria, padres),
                    f.promociones_avisadas,
                )
                for promo in nuevas:
                    AvisosServicio.crear(
                        db, id_cliente=f.id_cliente, tipo="deseo_promocion",
                        titulo="Promoción en tu lista de deseos",
                        mensaje=_mensaje_promocion(p.nombre, promos_filas[promo.id_promocion], moneda),
                    )
                    conteo["avisos_promocion"] += 1
                if nuevas:
                    f.promociones_avisadas = sorted(set(f.promociones_avisadas or []) | {n.id_promocion for n in nuevas})
            f.con_stock = d.nuevo.con_stock
            f.precio_observado = d.nuevo.precio
        return conteo

    @staticmethod
    def revisar_todas(db: Session) -> RevisionOut:
        """Recorre las empresas disponibles; confirma por empresa (un fallo no deshace las demás)."""
        from core.tenant import empresas_disponibles, fijar_contexto

        total = {"revisados": 0, "avisos_stock": 0, "avisos_precio": 0, "avisos_promocion": 0}
        empresas = 0
        for emp in empresas_disponibles(db):
            fijar_contexto(db, emp.id_tenant)
            try:
                conteo = ListaDeseosServicio.revisar_empresa(db)
                db.commit()
            except Exception:  # noqa: BLE001 - se registra y se sigue con la siguiente empresa
                db.rollback()
                log.exception("CU-I05: falló la revisión de la empresa %s", emp.id_tenant)
                continue
            empresas += 1
            for k in total:
                total[k] += conteo[k]
        return RevisionOut(empresas=empresas, **total)
