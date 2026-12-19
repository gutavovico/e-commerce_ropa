// Payloads literales de GET /api/v1/plataforma/salud y /salud/{id} capturados en pruebas-multitenant (2026-12-19).
import { DetalleSalud, PanelSalud } from '../modelos/salud-empresas.model';

export const PANEL_SALUD_LITERAL: PanelSalud = {
  "resumen": {
    "por_semaforo": {
      "sana": 0,
      "observacion": 1,
      "riesgo": 1,
      "baja": 0
    },
    "ingreso_mensual_estimado": "0.00",
    "moneda": "BOB",
    "vencen_15_dias": 0,
    "ventas_30": 0,
    "ventas_30_previos": 2,
    "oportunidades_plan": 1,
    "generado_en": "2026-12-19T07:29:29.211980Z"
  },
  "empresas": [
    {
      "id_tenant": 367,
      "codigo": "menshopping",
      "nombre": "Menshopping",
      "estado": "activa",
      "plan": "Básico",
      "puntaje": 25,
      "semaforo": "riesgo",
      "motivos": [
        "Sin ventas pagadas en los últimos 30 días",
        "Ningún empleado entra desde hace 39 días",
        "Sin actividad operativa en 30 días"
      ],
      "es_nueva": false,
      "oportunidad_plan": true,
      "componentes": {
        "comercial": 0,
        "personal": 0,
        "operativa": 0,
        "suscripcion": 25
      },
      "uso_plan": [
        {
          "recurso": "sucursales",
          "uso": 2,
          "limite": 2,
          "oportunidad": true
        },
        {
          "recurso": "empleados",
          "uso": 5,
          "limite": null,
          "oportunidad": false
        }
      ]
    },
    {
      "id_tenant": 1,
      "codigo": "fashionstore",
      "nombre": "FASHION STORE",
      "estado": "activa",
      "plan": "Profesional",
      "puntaje": 65,
      "semaforo": "observacion",
      "motivos": [
        "Sin ventas pagadas en los últimos 30 días"
      ],
      "es_nueva": false,
      "oportunidad_plan": false,
      "componentes": {
        "comercial": 0,
        "personal": 25,
        "operativa": 15,
        "suscripcion": 25
      },
      "uso_plan": [
        {
          "recurso": "sucursales",
          "uso": 4,
          "limite": 10,
          "oportunidad": false
        },
        {
          "recurso": "empleados",
          "uso": 4,
          "limite": null,
          "oportunidad": false
        }
      ]
    }
  ]
};

export const DETALLE_SALUD_LITERAL: DetalleSalud = {
  "empresa": {
    "id_tenant": 367,
    "codigo": "menshopping",
    "nombre": "Menshopping",
    "estado": "activa",
    "plan": "Básico",
    "puntaje": 25,
    "semaforo": "riesgo",
    "motivos": [
      "Sin ventas pagadas en los últimos 30 días",
      "Ningún empleado entra desde hace 39 días",
      "Sin actividad operativa en 30 días"
    ],
    "es_nueva": false,
    "oportunidad_plan": true,
    "componentes": {
      "comercial": 0,
      "personal": 0,
      "operativa": 0,
      "suscripcion": 25
    },
    "uso_plan": [
      {
        "recurso": "sucursales",
        "uso": 2,
        "limite": 2,
        "oportunidad": true
      },
      {
        "recurso": "empleados",
        "uso": 5,
        "limite": null,
        "oportunidad": false
      }
    ]
  },
  "senales": {
    "ventas_30": 0,
    "ventas_30_previos": 0,
    "monto_30": "0.00",
    "ultimo_acceso_personal": "2026-11-09T16:15:21.151179-04:00",
    "dias_sin_acceso": 39,
    "eventos_30": 0,
    "estado_suscripcion": "activa",
    "fecha_vencimiento": "2027-11-09",
    "dias_para_vencer": 325
  },
  "moneda": "BOB",
  "ventas_semanales": [
    {
      "semana": "2026-10-26",
      "ventas": 0,
      "monto": "0.00"
    },
    {
      "semana": "2026-11-02",
      "ventas": 0,
      "monto": "0.00"
    },
    {
      "semana": "2026-11-09",
      "ventas": 0,
      "monto": "0.00"
    },
    {
      "semana": "2026-11-16",
      "ventas": 0,
      "monto": "0.00"
    },
    {
      "semana": "2026-11-23",
      "ventas": 0,
      "monto": "0.00"
    },
    {
      "semana": "2026-11-30",
      "ventas": 0,
      "monto": "0.00"
    },
    {
      "semana": "2026-12-07",
      "ventas": 0,
      "monto": "0.00"
    },
    {
      "semana": "2026-12-14",
      "ventas": 0,
      "monto": "0.00"
    }
  ],
  "generado_en": "2026-12-19T07:29:35.216645Z"
};
