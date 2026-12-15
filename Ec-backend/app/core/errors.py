"""Jerarquia de excepciones de dominio de FashionStore.

Cada excepcion se traduce a un codigo HTTP en main.py mediante exception handlers.
Los services lanzan estas excepciones; los routers no las atrapan directamente.
"""


class DomainError(Exception):
    """Base para todas las excepciones de dominio."""

    def __init__(self, message: str = "Error de dominio", code: str = "DOMAIN_ERROR", datos: dict | None = None):
        self.message = message
        self.code = code
        # Campos adicionales de la respuesta (p. ej. `alternativas` de P2-CU15 A3). Nunca pisan
        # `detail` ni `code`.
        self.datos = datos or {}
        super().__init__(message)


class NotFoundError(DomainError):
    """Recurso no encontrado (HTTP 404)."""

    def __init__(self, message: str = "Recurso no encontrado", code: str = "NOT_FOUND"):
        super().__init__(message, code=code)


class ConflictError(DomainError):
    """Conflicto de estado o unicidad (HTTP 409)."""

    def __init__(self, message: str = "Conflicto", code: str = "CONFLICT", datos: dict | None = None):
        super().__init__(message, code=code, datos=datos)


class AuthenticationError(DomainError):
    """Token ausente, invalido o expirado (HTTP 401)."""

    def __init__(self, message: str = "No autenticado", code: str = "NOT_AUTHENTICATED"):
        super().__init__(message, code=code)


class AuthorizationError(DomainError):
    """Rol o alcance insuficiente (HTTP 403)."""

    def __init__(self, message: str = "Sin permiso", code: str = "FORBIDDEN"):
        super().__init__(message, code=code)


class UnprocessableEntityError(DomainError):
    """Entidad no procesable o regla semantica violada (HTTP 422)."""

    def __init__(self, message: str = "Entidad no procesable", code: str = "UNPROCESSABLE_ENTITY"):
        super().__init__(message, code=code)


class PaymentRequiredError(DomainError):
    """La pasarela denegó el cargo (HTTP 402).

    Se distingue de `ConflictError` a propósito: un 409 dice que la orden no admite pago, y un
    402 que el sistema está bien pero el cobro fue rechazado. El cliente necesita esa diferencia,
    porque solo la segunda situación permite reintentar con otro método.
    """

    def __init__(self, message: str = "Pago rechazado", code: str = "PAGO_RECHAZADO"):
        super().__init__(message, code=code)


class BadGatewayError(DomainError):
    """Un servicio externo respondió mal o no respondió a tiempo (HTTP 502).

    Se distingue de `ServiceUnavailableError` (503): este dice que el servicio está configurado y
    falló esta vez, así que reintentar tiene sentido; el 503 dice que no está disponible (p. ej. sin
    clave configurada).
    """

    def __init__(self, message: str = "El servicio externo falló", code: str = "SERVICIO_EXTERNO_FALLO"):
        super().__init__(message, code=code)


class TooManyRequestsError(DomainError):
    """Se superó el límite de peticiones por minuto (HTTP 429)."""

    def __init__(self, message: str = "Demasiadas peticiones", code: str = "DEMASIADAS_PETICIONES"):
        super().__init__(message, code=code)


class ServiceUnavailableError(DomainError):
    """Servicio externo no disponible o falla de integración técnica (HTTP 503)."""

    def __init__(
        self,
        message: str = "Servicio externo no disponible",
        code: str = "SERVICIO_NO_DISPONIBLE",
    ):
        super().__init__(message, code=code)


