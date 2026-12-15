/// Payloads LITERALES del backend de CU-I01, capturados de `pruebas-multitenant` el 2026-12-14 con
/// Gemini real (`BusquedaVisualServicio.buscar`). No se arman sobre los DTO: si el contrato cambia,
/// se vuelven a capturar.
library;

const String respuestaBusquedaVisualLiteral = '''
{"atributos_reconocidos": {"tipo_prenda": "camiseta", "color_dominante": "negro", "colores_secundarios": ["blanco"],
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
 ]}
''';

const String errorPrendaNoReconocidaLiteral =
    '{"detail": "No reconocimos una prenda en la foto. Prueba con otra donde la prenda se vea completa y con buena luz.", '
    '"code": "PRENDA_NO_RECONOCIDA"}';
