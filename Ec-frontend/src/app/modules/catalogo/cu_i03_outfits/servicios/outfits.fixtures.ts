/**
 * Payloads LITERALES del backend de CU-I03, capturados de `pruebas-multitenant` el 2026-12-18
 * (`OutfitsServicio.looks_de` para la blusa #3 vista por una clienta, `categorias` y `listar_looks`).
 * Variantes recortadas a 3 por prenda. Si el contrato cambia, se vuelven a capturar.
 */
import { CategoriaRol, Look, LookCurado } from '../modelos/outfits.model';

export const LOOKS_LITERAL = (JSON.parse(`{"looks": [
 {"id_look": 2, "curado": true, "nombre": "Oficina elegante", "motivos": [], "total": "1470.00", "moneda": "BOB", "prendas": [
  {"id_producto": 3, "nombre": "Blusa de satén fluido", "precio": "310.00", "imagen_url": "https://images.unsplash.com/photo-1564257631407-4deb1f99d992?w=800&auto=format&fit=crop&q=80", "rol": "superior",
   "variantes": [{"id_variante": 8, "id_talla": 7, "talla": "36", "color": "Champagne", "disponible": true}, {"id_variante": 7, "id_talla": 8, "talla": "38", "color": "Champagne", "disponible": true}, {"id_variante": 30, "id_talla": 8, "talla": "38", "color": "Marfil", "disponible": true}], "id_talla_recomendada": null},
  {"id_producto": 4, "nombre": "Pantalón sastre de tiro alto", "precio": "420.00", "imagen_url": "https://images.unsplash.com/photo-1509631179647-0177331693ae?w=800&auto=format&fit=crop&q=80", "rol": "inferior",
   "variantes": [{"id_variante": 10, "id_talla": 8, "talla": "38", "color": "Marfil", "disponible": true}, {"id_variante": 40, "id_talla": 8, "talla": "38", "color": "Ébano", "disponible": true}, {"id_variante": 11, "id_talla": 9, "talla": "40", "color": "Ébano", "disponible": true}], "id_talla_recomendada": null},
  {"id_producto": 2, "nombre": "Blazer estructurado en lana virgen", "precio": "740.00", "imagen_url": "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=800&auto=format&fit=crop&q=80", "rol": "abrigo",
   "variantes": [{"id_variante": 5, "id_talla": 8, "talla": "38", "color": "Camel", "disponible": true}, {"id_variante": 4, "id_talla": 9, "talla": "40", "color": "Camel", "disponible": true}, {"id_variante": 6, "id_talla": 10, "talla": "42", "color": "Camel", "disponible": true}], "id_talla_recomendada": null}]},
 {"id_look": null, "curado": false, "nombre": null, "motivos": ["Otros clientes las compraron juntas", "De la misma colección", "Colores que combinan"], "total": "1530.00", "moneda": "BOB", "prendas": [
  {"id_producto": 3, "nombre": "Blusa de satén fluido", "precio": "310.00", "imagen_url": "https://images.unsplash.com/photo-1564257631407-4deb1f99d992?w=800&auto=format&fit=crop&q=80", "rol": "superior",
   "variantes": [{"id_variante": 8, "id_talla": 7, "talla": "36", "color": "Champagne", "disponible": true}, {"id_variante": 7, "id_talla": 8, "talla": "38", "color": "Champagne", "disponible": true}, {"id_variante": 30, "id_talla": 8, "talla": "38", "color": "Marfil", "disponible": true}], "id_talla_recomendada": null},
  {"id_producto": 18, "nombre": "Falda asimétrica en satén de seda Lyon", "precio": "480.00", "imagen_url": "https://images.unsplash.com/photo-1583496661160-fb5886a0aaaa?w=800&auto=format&fit=crop&q=80", "rol": "inferior",
   "variantes": [{"id_variante": 131, "id_talla": 2, "talla": "S", "color": "Marfil", "disponible": true}, {"id_variante": 132, "id_talla": 3, "talla": "M", "color": "Camel", "disponible": true}], "id_talla_recomendada": 3},
  {"id_producto": 2, "nombre": "Blazer estructurado en lana virgen", "precio": "740.00", "imagen_url": "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=800&auto=format&fit=crop&q=80", "rol": "abrigo",
   "variantes": [{"id_variante": 5, "id_talla": 8, "talla": "38", "color": "Camel", "disponible": true}, {"id_variante": 4, "id_talla": 9, "talla": "40", "color": "Camel", "disponible": true}, {"id_variante": 6, "id_talla": 10, "talla": "42", "color": "Camel", "disponible": true}], "id_talla_recomendada": null}]}
]}`) as { looks: Look[] });

export const CATEGORIAS_LITERAL = JSON.parse(`[
 {"id_categoria": 5, "nombre": "Accesorios", "id_categoria_padre": null, "rol_outfit": "accesorio", "rol_efectivo": "accesorio"},
 {"id_categoria": 1, "nombre": "Camisas", "id_categoria_padre": null, "rol_outfit": "superior", "rol_efectivo": "superior"},
 {"id_categoria": 4, "nombre": "Chaquetas", "id_categoria_padre": null, "rol_outfit": "abrigo", "rol_efectivo": "abrigo"},
 {"id_categoria": 7, "nombre": "Coleccion Atelier", "id_categoria_padre": null, "rol_outfit": null, "rol_efectivo": null}
]`) as CategoriaRol[];

export const LOOKS_CURADOS_LITERAL = JSON.parse(`[
 {"id_look": 2, "nombre": "Oficina elegante", "activo": true, "prendas": [
  {"id_producto": 3, "nombre": "Blusa de satén fluido", "rol": "superior"},
  {"id_producto": 4, "nombre": "Pantalón sastre de tiro alto", "rol": "inferior"},
  {"id_producto": 2, "nombre": "Blazer estructurado en lana virgen", "rol": "abrigo"}]}
]`) as LookCurado[];
