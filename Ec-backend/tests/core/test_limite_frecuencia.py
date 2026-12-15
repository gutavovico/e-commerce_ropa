"""CU-I01 · T-04: límite de frecuencia con ventana deslizante (AC-10)."""

from core.limite_frecuencia import LimiteFrecuencia


class Reloj:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def test_diez_permitidas_y_la_undecima_rechazada():  # AC-10
    reloj = Reloj()
    limite = LimiteFrecuencia(10, 60, reloj)
    assert all(limite.permitir("ip:1.2.3.4") for _ in range(10))
    assert limite.permitir("ip:1.2.3.4") is False


def test_se_libera_al_pasar_la_ventana():
    reloj = Reloj()
    limite = LimiteFrecuencia(10, 60, reloj)
    for _ in range(10):
        limite.permitir("usuario:7")
    reloj.t += 59
    assert limite.permitir("usuario:7") is False
    reloj.t += 1.5
    assert limite.permitir("usuario:7") is True


def test_un_rechazo_no_consume_cupo():
    reloj = Reloj()
    limite = LimiteFrecuencia(1, 60, reloj)
    assert limite.permitir("a") is True
    for _ in range(5):
        assert limite.permitir("a") is False
    reloj.t += 61
    assert limite.permitir("a") is True


def test_claves_independientes():
    limite = LimiteFrecuencia(1, 60, Reloj())
    assert limite.permitir("usuario:1") is True
    assert limite.permitir("usuario:2") is True
    assert limite.permitir("usuario:1") is False


def test_purga_claves_viejas():
    reloj = Reloj()
    limite = LimiteFrecuencia(1, 60, reloj)
    for i in range(1000):
        limite.permitir(f"ip:{i}")
    reloj.t += 120
    limite.permitir("ip:nueva")
    assert len(limite._usos) == 1
