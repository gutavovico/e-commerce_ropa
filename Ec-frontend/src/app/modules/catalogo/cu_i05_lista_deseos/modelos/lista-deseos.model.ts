/** CU-I05 · Contratos de `/api/v1/lista-deseos`. Los importes llegan como cadena (FastAPI serializa Decimal). */

export interface Deseo {
  id_producto: number;
  nombre: string;
  imagen_url: string | null;
  id_talla: number | null;
  talla: string | null;
  precio_referencia: string;
  precio_actual: string;
  moneda: string;
  con_stock: boolean;
  alertas: boolean;
  creado_en: string;
}

export interface ListaDeseos {
  alertas_activas: boolean;
  items: Deseo[];
}

/** Resultado de pulsar el corazón: `null` si no se hizo nada (visitante enviado al login). */
export type ResultadoAlternar = 'anadido' | 'quitado' | null;
