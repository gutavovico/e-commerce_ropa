import { ComprobanteTransferencia, ResultadoReposicion } from '../modelos/reposicion.model';

/** Respuesta literal de `GET /api/v1/reposicion` (serializada por el backend real con datos de prueba). */
export const REPOSICION_LITERAL: ResultadoReposicion = {
  ventana: 30,
  objetivo: 14,
  reposicion: [
    {
      id_sucursal: 2,
      sucursal: 'Boutique Central Santa Cruz',
      id_variante: 10,
      sku: 'PAN-LIN-S-NEG',
      producto: 'Pantalón de lino',
      talla: 'S',
      color: 'Negro',
      id_temporada: 1,
      disponible: 0,
      stock_minimo: 1,
      vendidas: 0,
      ventas_diarias: '0.0000',
      cobertura_dias: null,
      sugerido: 2,
      prediccion_ml: null,
    },
    {
      id_sucursal: 1,
      sucursal: 'Atelier Serrano',
      id_variante: 7,
      sku: 'BLU-SED-M-MAR',
      producto: 'Blusa de seda',
      talla: 'M',
      color: 'Marfil',
      id_temporada: 1,
      disponible: 1,
      stock_minimo: 2,
      vendidas: 30,
      ventas_diarias: '1.0000',
      cobertura_dias: '1.00',
      sugerido: 13,
      prediccion_ml: { demanda_esperada: 25, periodo: '2027-01' },
    },
  ],
  transferencias: [
    {
      id_sucursal_origen: 3,
      origen: 'Equipetrol',
      id_sucursal_destino: 1,
      destino: 'Atelier Serrano',
      id_variante: 7,
      sku: 'BLU-SED-M-MAR',
      producto: 'Blusa de seda',
      talla: 'M',
      color: 'Marfil',
      id_temporada: 1,
      cantidad: 10,
      motivo:
        'Origen: 12 uds, mínimo 2, 0 vendidas (sin movimiento). Destino: 1 uds, mínimo 2, 30 vendidas (1 días de cobertura); objetivo 14 días.',
      puede_aprobar: true,
    },
  ],
};

/** Lo que ve el encargado de la sucursal de destino: la transferencia que le llega, sin poder aprobarla. */
export const DESTINO_LITERAL: ResultadoReposicion = {
  ...REPOSICION_LITERAL,
  transferencias: REPOSICION_LITERAL.transferencias.map((t) => ({ ...t, puede_aprobar: false })),
};

export const VACIO_LITERAL: ResultadoReposicion = { ventana: 30, objetivo: 14, reposicion: [], transferencias: [] };

/** Comprobante literal de CU24 tras aprobar (prueba de integración contra la rama de pruebas). */
export const COMPROBANTE_LITERAL: ComprobanteTransferencia = {
  mensaje: 'Transferencia inter-sucursal completada exitosamente.',
  id_sucursal_origen: 3,
  id_sucursal_destino: 1,
  id_variante: 7,
  sku: 'BLU-SED-M-MAR',
  cantidad_transferida: 10,
  saldo_origen_nuevo: 2,
  saldo_destino_nuevo: 11,
  fecha: '2026-12-18T09:20:11.482913Z',
};
