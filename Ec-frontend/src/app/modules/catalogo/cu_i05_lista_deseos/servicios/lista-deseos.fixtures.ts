import { Deseo, ListaDeseos } from '../modelos/lista-deseos.model';

/** Respuesta literal de `PUT /api/v1/lista-deseos/1` en `pruebas-multitenant` (cliente de FASHION STORE). */
export const DESEO_LITERAL: Deseo = {
  id_producto: 1,
  nombre: 'Vestido plisado en seda natural',
  imagen_url: 'https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=800&auto=format&fit=crop&q=80',
  id_talla: 8,
  talla: '38',
  precio_referencia: '756.50',
  precio_actual: '756.50',
  moneda: 'BOB',
  con_stock: true,
  alertas: true,
  creado_en: '2026-12-18T06:25:42.846327-04:00',
};

/** `GET /api/v1/lista-deseos` con esa prenda, más otra que bajó de precio y no tiene stock de su talla. */
export const LISTA_LITERAL: ListaDeseos = {
  alertas_activas: true,
  items: [
    DESEO_LITERAL,
    {
      ...DESEO_LITERAL,
      id_producto: 4,
      nombre: 'Blazer sastre de lana fría',
      id_talla: null,
      talla: null,
      precio_referencia: '1200.00',
      precio_actual: '960.00',
      con_stock: false,
      alertas: false,
    },
  ],
};

export const LISTA_VACIA_LITERAL: ListaDeseos = { alertas_activas: true, items: [] };
