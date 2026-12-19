/** CU-I06 · Panel de salud de empresas. Importes como cadena decimal (FastAPI serializa Decimal así). */

export type Semaforo = 'sana' | 'observacion' | 'riesgo' | 'baja';

export interface UsoPlan {
  recurso: 'sucursales' | 'empleados' | string;
  uso: number;
  limite: number | null;
  oportunidad: boolean;
}

export interface EmpresaSalud {
  id_tenant: number;
  codigo: string;
  nombre: string;
  estado: string;
  plan: string | null;
  puntaje: number | null;
  semaforo: Semaforo;
  motivos: string[];
  es_nueva: boolean;
  oportunidad_plan: boolean;
  componentes: Record<string, number>;
  uso_plan: UsoPlan[];
}

export interface ResumenSalud {
  por_semaforo: Record<Semaforo, number>;
  ingreso_mensual_estimado: string;
  moneda: string;
  vencen_15_dias: number;
  ventas_30: number;
  ventas_30_previos: number;
  oportunidades_plan: number;
  generado_en: string;
}

export interface PanelSalud {
  resumen: ResumenSalud;
  empresas: EmpresaSalud[];
}

export interface SenalesEmpresa {
  ventas_30: number;
  ventas_30_previos: number;
  monto_30: string;
  ultimo_acceso_personal: string | null;
  dias_sin_acceso: number | null;
  eventos_30: number;
  estado_suscripcion: string | null;
  fecha_vencimiento: string | null;
  dias_para_vencer: number | null;
}

export interface VentaSemana {
  semana: string;
  ventas: number;
  monto: string;
}

export interface DetalleSalud {
  empresa: EmpresaSalud;
  senales: SenalesEmpresa;
  moneda: string;
  ventas_semanales: VentaSemana[];
  generado_en: string;
}
