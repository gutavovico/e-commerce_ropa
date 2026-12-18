/** CU-I03 · Outfits «Completa el look». Contrato de `/api/v1/outfits` (`.specs/changes/CU-I03-outfits/plan.md`). */

export type RolOutfit = 'superior' | 'inferior' | 'completa' | 'abrigo' | 'accesorio';

export interface VarianteLook {
  id_variante: number;
  id_talla: number;
  talla: string;
  color: string;
  disponible: boolean;
}

export interface PrendaLook {
  id_producto: number;
  nombre: string;
  precio: string;
  imagen_url: string | null;
  rol: RolOutfit;
  variantes: VarianteLook[];
  id_talla_recomendada: number | null;
}

export interface Look {
  id_look: number | null;
  curado: boolean;
  nombre: string | null;
  motivos: string[];
  total: string;
  moneda: string;
  prendas: PrendaLook[];
}

export interface CategoriaRol {
  id_categoria: number;
  nombre: string;
  id_categoria_padre: number | null;
  rol_outfit: RolOutfit | null;
  rol_efectivo: RolOutfit | null;
}

export interface LookCurado {
  id_look: number;
  nombre: string;
  activo: boolean;
  prendas: { id_producto: number; nombre: string; rol: RolOutfit | null }[];
}

export interface LookCuradoEntrada {
  nombre: string;
  activo: boolean;
  ids_producto: number[];
}

export const ROLES_OUTFIT: readonly RolOutfit[] = ['superior', 'inferior', 'completa', 'abrigo', 'accesorio'];

export const TEXTO_ROL: Record<RolOutfit, string> = {
  superior: 'Parte de arriba',
  inferior: 'Parte de abajo',
  completa: 'Pieza completa',
  abrigo: 'Abrigo',
  accesorio: 'Accesorio',
};

/** Variante inicial de una prenda del look: disponible y, si se puede, de la talla recomendada (CU-I02). */
export function variantePorDefecto(prenda: PrendaLook): VarianteLook | null {
  const disponibles = prenda.variantes.filter((v) => v.disponible);
  return (
    disponibles.find((v) => v.id_talla === prenda.id_talla_recomendada) ?? disponibles[0] ?? null
  );
}
