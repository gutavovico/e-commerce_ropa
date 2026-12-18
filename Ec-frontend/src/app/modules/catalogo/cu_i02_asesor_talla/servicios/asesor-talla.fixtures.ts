/**
 * Payloads LITERALES del backend de CU-I02, capturados de `pruebas-multitenant` el 2026-12-14
 * (`AsesorTallaServicio.recomendar` y `listar_guias`). `CALCE_LITERAL` sigue la forma exacta de
 * `CalcePrendaOut`: en la rama no había cambios de prenda con los que capturarlo. Si el contrato cambia,
 * se vuelven a capturar.
 */
import { AsesorTalla, CalcePrenda, GuiaTallas } from '../modelos/asesor-talla.model';

const GUIA_VESTIDOS = `{"id_categoria": 3, "categoria": "Vestidos", "filas": [
  {"id_talla": 7, "codigo": "36", "busto": [80, 85], "cintura": [60, 65], "cadera": [86, 91]},
  {"id_talla": 8, "codigo": "38", "busto": [86, 91], "cintura": [66, 71], "cadera": [92, 97]},
  {"id_talla": 9, "codigo": "40", "busto": [92, 97], "cintura": [72, 77], "cadera": [98, 103]}]}`;

export const ASESOR_CLIENTE_LITERAL = JSON.parse(`{"recomendacion": {"id_talla": 8, "codigo": "38", "confianza": "alta",
  "motivos": ["Según tus medidas y la guía de tallas de Vestidos (3 de tus medidas encajan)"]},
  "sin_recomendacion": null, "guia": ${GUIA_VESTIDOS}, "calce": null}`) as AsesorTalla;

export const ASESOR_VISITANTE_LITERAL = JSON.parse(
  `{"recomendacion": null, "sin_recomendacion": "SIN_SESION", "guia": ${GUIA_VESTIDOS}, "calce": null}`,
) as AsesorTalla;

export const ASESOR_SIN_DATOS_LITERAL = JSON.parse(
  `{"recomendacion": null, "sin_recomendacion": "SIN_DATOS", "guia": null, "calce": null}`,
) as AsesorTalla;

export const GUIAS_LITERAL = JSON.parse(`[${GUIA_VESTIDOS}]`) as GuiaTallas[];

export const CALCE_LITERAL = JSON.parse(
  `[{"id_producto": 13, "nombre": "Top lencero en lino y seda Milano", "cambios": 3, "a_mayor": 3, "a_menor": 0, "calce": "pequeno"}]`,
) as CalcePrenda[];
