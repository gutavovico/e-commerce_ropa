/**
 * Payloads LITERALES del backend (CU-I01), capturados de `pruebas-multitenant` el 2026-12-14 con
 * Gemini real (`BusquedaVisualServicio.buscar` e `IndiceVisualServicio.listar`). No se arman a mano
 * sobre la interfaz: si el contrato cambia, se vuelven a capturar.
 */
import { BusquedaVisualRespuesta, PrendaIndice } from '../modelos/busqueda-visual.model';

export const RESPUESTA_BUSQUEDA_LITERAL = JSON.parse(`{
  "atributos_reconocidos": {"tipo_prenda": "camiseta", "color_dominante": "negro", "colores_secundarios": ["blanco"],
    "estampado": "otro", "largo": "corto", "silueta": "holgada", "manga": "corta", "escote": "redondo", "tejido": "algodon"},
  "resultados": [
    {"id_producto": 13, "nombre": "Top lencero en lino y seda Milano", "precio": "240.00", "moneda": "BOB",
     "imagen_url": "https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?w=800&auto=format&fit=crop&q=80",
     "puntuacion": 100, "coincidencias": ["tipo_prenda", "color_dominante", "estampado", "largo", "silueta", "manga", "escote", "tejido"],
     "disponible": true, "sucursales": [{"id_sucursal": 1, "nombre": "Atelier Serrano - Madrid", "cantidad": 18}]},
    {"id_producto": 15, "nombre": "Suéter de cuello cisne en lana merino & cachemira", "precio": "460.00", "moneda": "BOB",
     "imagen_url": "https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=800&auto=format&fit=crop&q=80",
     "puntuacion": 57, "coincidencias": ["tipo_prenda", "estampado", "manga", "escote", "tejido"],
     "disponible": true, "sucursales": [{"id_sucursal": 1, "nombre": "Atelier Serrano - Madrid", "cantidad": 18}]}
  ]
}`) as BusquedaVisualRespuesta;

export const INDICE_LITERAL = JSON.parse(`[
  {"id_producto": 13, "nombre": "Top lencero en lino y seda Milano",
   "imagen_url": "https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?w=800&auto=format&fit=crop&q=80",
   "estado": "indexado", "origen": "ia",
   "atributos": {"tipo_prenda": "camiseta", "color_dominante": "negro", "colores_secundarios": ["blanco"], "estampado": "otro",
     "largo": "corto", "silueta": "holgada", "manga": "corta", "escote": "redondo", "tejido": "algodon"},
   "motivo_fallo": null},
  {"id_producto": 14, "nombre": "Pantalón palazzo en punto milanés",
   "imagen_url": "https://images.unsplash.com/photo-1508296695146-257a814070b4?w=800&auto=format&fit=crop&q=80",
   "estado": "fallido", "origen": "ia", "atributos": null, "motivo_fallo": "La imagen no muestra una prenda reconocible."}
]`) as PrendaIndice[];
