/** CU-I04 · Contratos de `/api/v1/reposicion`. Los decimales llegan como cadena (FastAPI). */

export interface PrediccionMl {
  demanda_esperada: number;
  periodo: string;
}

export interface FilaReposicion {
  id_sucursal: number;
  sucursal: string;
  id_variante: number;
  sku: string;
  producto: string;
  talla: string | null;
  color: string | null;
  id_temporada: number;
  disponible: number;
  stock_minimo: number;
  vendidas: number;
  ventas_diarias: string;
  /** `null` = sin movimiento (no hubo ventas en la ventana). */
  cobertura_dias: string | null;
  sugerido: number;
  prediccion_ml: PrediccionMl | null;
}

export interface TransferenciaSugerida {
  id_sucursal_origen: number;
  origen: string;
  id_sucursal_destino: number;
  destino: string;
  id_variante: number;
  sku: string;
  producto: string;
  talla: string | null;
  color: string | null;
  id_temporada: number;
  cantidad: number;
  motivo: string;
  /** Solo quien entrega aprueba: el administrador, o el encargado si el origen es suyo. */
  puede_aprobar: boolean;
}

export interface ResultadoReposicion {
  ventana: number;
  objetivo: number;
  reposicion: FilaReposicion[];
  transferencias: TransferenciaSugerida[];
}

export interface AprobarTransferencia {
  id_sucursal_origen: number;
  id_sucursal_destino: number;
  id_variante: number;
  id_temporada: number;
  cantidad: number;
}

export interface ComprobanteTransferencia {
  mensaje: string;
  id_sucursal_origen: number;
  id_sucursal_destino: number;
  id_variante: number;
  sku: string;
  cantidad_transferida: number;
  saldo_origen_nuevo: number;
  saldo_destino_nuevo: number;
  fecha: string;
}

export const VENTANA = { min: 7, max: 90, defecto: 30 } as const;
export const OBJETIVO = { min: 7, max: 60, defecto: 14 } as const;
