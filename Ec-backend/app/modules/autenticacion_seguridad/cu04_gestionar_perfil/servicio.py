"""Servicio de dominio para CU04: Gestionar Perfil del Cliente."""

from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from modules.autenticacion_seguridad.cu04_gestionar_perfil.esquemas import (
    PerfilClienteOut,
    PerfilClienteUpdateIn,
    ResumenAtelierOut,
)
from modules.autenticacion_seguridad.modelos import ClienteORM, UsuarioORM
from modules.seguridad.cu30_bitacora.servicio import ServicioBitacoraAuditoria

MEDIDAS_CLIENTE = ("altura_cm", "busto_cm", "cintura_cm", "cadera_cm")  # CU-I02

_MESES_ES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]


class ServicioPerfilCliente:
    """Orquesta la consulta y actualización atómica del perfil del cliente."""

    @staticmethod
    def _calcular_miembro_desde(fecha_registro: datetime) -> str:
        """Formatea la fecha de registro en texto amigable de alta costura."""
        try:
            mes = _MESES_ES[fecha_registro.month - 1]
            return f"{mes} {fecha_registro.year}"
        except Exception:
            return "Miembro Exclusivo"

    @classmethod
    def obtener_perfil(cls, db: Session, usuario: UsuarioORM) -> PerfilClienteOut:
        """Construye y devuelve el DTO consolidado de perfil del cliente."""
        # Asegurar que el registro de cliente exista de manera consistente
        cliente = usuario.cliente
        if cliente is None:
            cliente = ClienteORM(
                id_cliente=usuario.id_usuario,
                acepta_marketing=True,
            )
            db.add(cliente)
            db.commit()
            db.refresh(usuario)
            cliente = usuario.cliente

        fecha_nac = None
        if cliente.fecha_nacimiento:
            fecha_nac = (
                cliente.fecha_nacimiento.date()
                if isinstance(cliente.fecha_nacimiento, datetime)
                else cliente.fecha_nacimiento
            )

        return PerfilClienteOut(
            id_usuario=usuario.id_usuario,
            numero_socio=f"#{usuario.id_usuario:04d}",
            email=usuario.email,
            rol=str(usuario.rol),
            fecha_registro=usuario.fecha_registro,
            miembro_desde=cls._calcular_miembro_desde(usuario.fecha_registro),
            ultimo_acceso=usuario.ultimo_acceso,
            nombres=usuario.nombres,
            apellidos=usuario.apellidos,
            telefono=usuario.telefono,
            fecha_nacimiento=fecha_nac,
            genero=cliente.genero,
            talla_preferida=cliente.talla_preferida,
            ciudad_preferida=cliente.ciudad_preferida,
            acepta_marketing=cliente.acepta_marketing,
            altura_cm=cliente.altura_cm,
            busto_cm=cliente.busto_cm,
            cintura_cm=cliente.cintura_cm,
            cadera_cm=cliente.cadera_cm,
            resumen_atelier=cls._resumen_atelier(db, usuario.id_usuario),
        )

    @classmethod
    def actualizar_perfil(
        cls,
        db: Session,
        usuario: UsuarioORM,
        datos: PerfilClienteUpdateIn,
    ) -> PerfilClienteOut:
        """Actualiza atómicamente los datos de usuario y cliente, persistiendo en PostgreSQL."""
        # Actualización de campos de UsuarioORM
        if datos.nombres is not None:
            usuario.nombres = datos.nombres.strip()
        if datos.apellidos is not None:
            usuario.apellidos = datos.apellidos.strip()
        if datos.telefono is not None:
            usuario.telefono = datos.telefono.strip() if datos.telefono.strip() else None

        # Asegurar entidad ClienteORM
        cliente = usuario.cliente
        if cliente is None:
            cliente = ClienteORM(
                id_cliente=usuario.id_usuario,
                acepta_marketing=True,
            )
            db.add(cliente)

        # Actualización de campos de ClienteORM
        if datos.fecha_nacimiento is not None:
            cliente.fecha_nacimiento = datos.fecha_nacimiento
        if datos.genero is not None:
            cliente.genero = datos.genero
        if datos.talla_preferida is not None:
            cliente.talla_preferida = datos.talla_preferida
        if datos.ciudad_preferida is not None:
            cliente.ciudad_preferida = datos.ciudad_preferida
        if datos.acepta_marketing is not None:
            cliente.acepta_marketing = datos.acepta_marketing
        medidas_cambiadas = False
        for medida in MEDIDAS_CLIENTE:  # CU-I02 (AC-6)
            valor = getattr(datos, medida)
            if valor is not None:
                setattr(cliente, medida, valor)
                medidas_cambiadas = True
        if medidas_cambiadas:  # AC-12: sin los valores
            ServicioBitacoraAuditoria.registrar_evento_seguro(
                id_usuario=usuario.id_usuario,
                accion="MEDIDAS_ACTUALIZADAS",
                tabla_modulo="autenticacion_seguridad.perfil",
                db=db,
            )

        db.add(usuario)
        if cliente is not None:
            db.add(cliente)
        db.commit()
        db.refresh(usuario)
        if usuario.cliente is not None:
            db.refresh(usuario.cliente)

        return cls.obtener_perfil(db, usuario)

    @classmethod
    def borrar_medidas(cls, db: Session, usuario: UsuarioORM) -> None:
        """CU-I02 (AC-6): el cliente borra sus medidas."""
        cliente = usuario.cliente
        if cliente is not None:
            for medida in MEDIDAS_CLIENTE:
                setattr(cliente, medida, None)
            db.add(cliente)
        ServicioBitacoraAuditoria.registrar_evento_seguro(
            id_usuario=usuario.id_usuario,
            accion="MEDIDAS_BORRADAS",
            tabla_modulo="autenticacion_seguridad.perfil",
            db=db,
        )
        db.commit()

    @staticmethod
    def _resumen_atelier(db: Session, id_cliente: int) -> ResumenAtelierOut:
        """Visitas = reservas atendidas; boutiques = sucursales distintas con una reserva atendida o una
        compra pagada. Solo de la tienda del portal (RLS); sin tienda en contexto, ceros. Lectura de reservas y
        ventas (otros paquetes) con SQL de solo lectura."""
        fila = db.execute(text("""
            SELECT
              (SELECT count(*) FROM fashionstore.reservas r
                WHERE r.id_cliente = :c AND CAST(r.estado AS VARCHAR) = 'atendida') AS visitas,
              (SELECT count(DISTINCT s) FROM (
                  SELECT r.id_sucursal AS s FROM fashionstore.reservas r
                   WHERE r.id_cliente = :c AND CAST(r.estado AS VARCHAR) = 'atendida'
                  UNION
                  SELECT v.id_sucursal FROM fashionstore.ventas v
                   WHERE v.id_cliente = :c AND CAST(v.estado AS VARCHAR) = 'pagada' AND v.id_sucursal IS NOT NULL
              ) t) AS boutiques
        """), {"c": id_cliente}).first()
        try:
            return ResumenAtelierOut(visitas_registradas=int(fila.visitas), boutiques_visitadas=int(fila.boutiques))
        except (AttributeError, TypeError, ValueError):  # sesión simulada en pruebas unitarias
            return ResumenAtelierOut()
