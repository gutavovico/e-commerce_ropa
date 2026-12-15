/**
 * CU-I01 · Búsqueda visual por foto. Contrato de `/api/v1/busqueda-visual`
 * (`.specs/changes/CU-I01-busqueda-visual/plan.md`). Los importes llegan como cadena (`Decimal`).
 */

export type AtributoVisual =
  | 'tipo_prenda'
  | 'color_dominante'
  | 'estampado'
  | 'largo'
  | 'silueta'
  | 'manga'
  | 'escote'
  | 'tejido';

export interface AtributosVisuales {
  tipo_prenda: string | null;
  color_dominante: string | null;
  colores_secundarios: string[];
  estampado: string | null;
  largo: string | null;
  silueta: string | null;
  manga: string | null;
  escote: string | null;
  tejido: string | null;
}

export interface EstadoBusquedaVisual {
  disponible: boolean;
  motivo: 'SIN_IA' | 'PLAN' | null;
}

export interface SucursalStock {
  id_sucursal: number;
  nombre: string;
  cantidad: number;
}

export interface ResultadoVisual {
  id_producto: number;
  nombre: string;
  precio: string;
  moneda: string;
  imagen_url: string | null;
  puntuacion: number;
  coincidencias: AtributoVisual[];
  disponible: boolean;
  sucursales: SucursalStock[];
}

export interface BusquedaVisualRespuesta {
  atributos_reconocidos: AtributosVisuales;
  resultados: ResultadoVisual[];
}

export type EstadoIndice = 'pendiente' | 'indexado' | 'fallido';

export interface PrendaIndice {
  id_producto: number;
  nombre: string;
  imagen_url: string | null;
  estado: EstadoIndice;
  origen: 'ia' | 'manual' | null;
  atributos: AtributosVisuales | null;
  motivo_fallo: string | null;
}

export interface Indexacion {
  indexadas: number;
  fallidas: { id_producto: number; motivo: string }[];
  pendientes_restantes: number;
}

/** Vocabulario cerrado del backend (`vocabulario.py`), para los desplegables del panel. */
export const VOCABULARIO_VISUAL: Record<AtributoVisual, readonly string[]> = {
  tipo_prenda: [
    'vestido', 'blusa', 'camisa', 'camiseta', 'top', 'falda', 'pantalon', 'jean', 'short',
    'chaqueta', 'abrigo', 'saco', 'sueter', 'enterizo', 'conjunto', 'otro',
  ],
  color_dominante: [
    'negro', 'blanco', 'beige', 'gris', 'marron', 'rojo', 'rosa', 'naranja', 'amarillo', 'verde',
    'azul', 'celeste', 'morado', 'dorado', 'plateado', 'multicolor',
  ],
  estampado: ['liso', 'floral', 'rayas', 'cuadros', 'lunares', 'animal', 'geometrico', 'abstracto', 'otro'],
  largo: ['corto', 'medio', 'midi', 'largo', 'no_aplica'],
  silueta: ['ajustada', 'recta', 'holgada', 'evase', 'oversize'],
  manga: ['sin_manga', 'tirantes', 'corta', 'tres_cuartos', 'larga', 'globo'],
  escote: ['redondo', 'v', 'cuadrado', 'barco', 'halter', 'cuello_camisa', 'alto', 'no_aplica'],
  tejido: ['algodon', 'denim', 'seda_satin', 'punto', 'lino', 'cuero', 'encaje', 'gasa', 'otro'],
};

export const ATRIBUTOS_VISUALES = Object.keys(VOCABULARIO_VISUAL) as AtributoVisual[];

export const NOMBRE_ATRIBUTO: Record<AtributoVisual, string> = {
  tipo_prenda: 'Tipo',
  color_dominante: 'Color',
  estampado: 'Estampado',
  largo: 'Largo',
  silueta: 'Silueta',
  manga: 'Manga',
  escote: 'Escote',
  tejido: 'Tejido',
};

const TEXTO_VALOR: Record<string, string> = {
  pantalon: 'pantalón',
  sueter: 'suéter',
  marron: 'marrón',
  geometrico: 'geométrico',
  evase: 'evasé',
  sin_manga: 'sin manga',
  tres_cuartos: 'tres cuartos',
  cuello_camisa: 'cuello camisa',
  no_aplica: 'no aplica',
  seda_satin: 'seda / satén',
  algodon: 'algodón',
  v: 'en V',
};

/** Valor del vocabulario tal como se muestra («sin_manga» → «sin manga»). */
export function textoValor(valor: string | null | undefined): string {
  if (!valor) {
    return '';
  }
  return TEXTO_VALOR[valor] ?? valor.replace(/_/g, ' ');
}

/** Atributos reconocidos como chips legibles, en el orden del vocabulario. */
export function chipsDeAtributos(atributos: AtributosVisuales): string[] {
  return ATRIBUTOS_VISUALES.map((a) => atributos[a])
    .filter((v): v is string => !!v && v !== 'no_aplica')
    .map(textoValor);
}

/** Texto para la búsqueda por texto cuando no hubo coincidencias (AC-4): tipo, color y estampado. */
export function textoParaBuscar(atributos: AtributosVisuales): string {
  return [atributos.tipo_prenda, atributos.color_dominante, atributos.estampado]
    .filter((v): v is string => !!v && v !== 'otro' && v !== 'liso')
    .map(textoValor)
    .join(' ');
}
