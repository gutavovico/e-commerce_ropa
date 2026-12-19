"""Router centralizador del paquete de dominio catalogo."""

from fastapi import APIRouter

from modules.catalogo.cu05_consultar_catalogo.router import (
    router as cu05_router,
)
from modules.catalogo.cu06_buscar_filtrar.router import (
    router as cu06_router,
)
from modules.catalogo.cu07_detalle_producto.router import (
    router as cu07_router,
)
from modules.catalogo.cu09_disponibilidad.router import (
    router as cu09_router,
)
from modules.catalogo.cu10_vestidor_virtual.router import (
    router as cu10_router,
)
from modules.catalogo.cu18_recomendaciones.router import (
    router as cu18_router,
)
from modules.catalogo.cu19_asistente_chatbot.router import (
    router as cu19_router,
)
from modules.catalogo.cu24_temporadas_colecciones.router import (
    router as cu24_temporadas_colecciones_router,
)
from modules.catalogo.cu36_colecciones.router import (
    router as cu36_router,
)
from modules.catalogo.cu_i01_busqueda_visual.router import (
    router as cu_i01_router,
)
from modules.catalogo.cu_i02_asesor_talla.router import (
    router as cu_i02_router,
)
from modules.catalogo.cu_i03_outfits.router import (
    router as cu_i03_router,
)
from modules.catalogo.cu_i05_lista_deseos.router import (
    router as cu_i05_router,
)

router = APIRouter()

# Montar endpoints de cada caso de uso del paquete de catalogo
router.include_router(cu05_router)
router.include_router(cu06_router)
router.include_router(cu07_router)
router.include_router(cu09_router)
router.include_router(cu10_router)
router.include_router(cu18_router)
router.include_router(cu19_router)
router.include_router(cu24_temporadas_colecciones_router)
router.include_router(cu36_router)
router.include_router(cu_i01_router)
router.include_router(cu_i02_router)
router.include_router(cu_i03_router)
router.include_router(cu_i05_router)
