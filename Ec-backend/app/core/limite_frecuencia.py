"""Límite de frecuencia en memoria con ventana deslizante (CU-I01, AC-10).

Guarda las marcas de tiempo por clave (`usuario:<id>` o `ip:<dirección>`) en el proceso. Es válido
mientras el backend corra en **una sola instancia** (Render hoy); con varias, cada una contaría por su
lado y haría falta un almacén compartido.

Se usa `time.monotonic` y no la hora de pared: solo mide intervalos, así que no depende de la zona
horaria (`core/tiempo.py`) ni de ajustes del reloj.
"""

import threading
import time
from collections import deque
from typing import Callable, Deque, Dict


class LimiteFrecuencia:
    """Permite como máximo `maximo` usos por clave dentro de `ventana_segundos`."""

    def __init__(
        self,
        maximo: int,
        ventana_segundos: float,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self.maximo = maximo
        self.ventana = ventana_segundos
        self._reloj = reloj
        self._usos: Dict[str, Deque[float]] = {}
        self._cerrojo = threading.Lock()

    def permitir(self, clave: str) -> bool:
        """Registra un uso y devuelve `True`, o devuelve `False` sin registrarlo si se superó el límite."""
        ahora = self._reloj()
        limite = ahora - self.ventana
        with self._cerrojo:
            usos = self._usos.setdefault(clave, deque())
            while usos and usos[0] <= limite:
                usos.popleft()
            if len(usos) >= self.maximo:
                return False
            usos.append(ahora)
            self._purgar(limite)
            return True

    def _purgar(self, limite: float) -> None:
        """Quita las claves sin usos recientes para que la memoria no crezca sin fin."""
        if len(self._usos) < 1000:
            return
        vacias = [c for c, u in self._usos.items() if not u or u[-1] <= limite]
        for clave in vacias:
            del self._usos[clave]
