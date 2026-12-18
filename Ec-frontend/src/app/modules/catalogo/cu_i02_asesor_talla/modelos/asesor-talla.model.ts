/** CU-I02 · Asesor de talla. Contrato de `/api/v1/asesor-talla` (`.specs/changes/CU-I02-asesor-talla/plan.md`). */

export type Confianza = 'alta' | 'media' | 'baja';
export type SinRecomendacion = 'SIN_SESION' | 'SIN_DATOS' | 'TALLA_UNICA';
export type Calce = 'pequeno' | 'grande';
export type Medida = 'busto' | 'cintura' | 'cadera';

export interface RecomendacionTalla {
  id_talla: number;
  codigo: string;
  confianza: Confianza;
  motivos: string[];
}

export interface FilaGuia {
  id_talla: number;
  codigo: string;
  busto: [number, number] | null;
  cintura: [number, number] | null;
  cadera: [number, number] | null;
}

export interface GuiaTallas {
  id_categoria: number;
  categoria: string;
  filas: FilaGuia[];
}

export interface AsesorTalla {
  recomendacion: RecomendacionTalla | null;
  sin_recomendacion: SinRecomendacion | null;
  guia: GuiaTallas | null;
  calce: Calce | null;
}

export interface FilaGuiaEntrada {
  id_talla: number;
  busto_min: number | null;
  busto_max: number | null;
  cintura_min: number | null;
  cintura_max: number | null;
  cadera_min: number | null;
  cadera_max: number | null;
}

export interface CalcePrenda {
  id_producto: number;
  nombre: string;
  cambios: number;
  a_mayor: number;
  a_menor: number;
  calce: Calce | null;
}

export interface CategoriaAdmin {
  id_categoria: number;
  nombre: string;
}

export interface TallaAdmin {
  id_talla: number;
  codigo: string;
  orden: number;
}

export const MEDIDAS: readonly Medida[] = ['busto', 'cintura', 'cadera'];

export const TEXTO_CONFIANZA: Record<Confianza, string> = {
  alta: 'confianza alta',
  media: 'confianza media',
  baja: 'confianza baja',
};

export const TEXTO_CALCE: Record<Calce, string> = {
  pequeno: 'Talla pequeño',
  grande: 'Talla grande',
};

/** «80–85» o «—» para una celda de la guía. */
export function textoRango(rango: [number, number] | null): string {
  return rango ? `${rango[0]}–${rango[1]}` : '—';
}
