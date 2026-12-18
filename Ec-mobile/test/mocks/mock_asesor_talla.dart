/// Payloads LITERALES del backend de CU-I02, capturados de `pruebas-multitenant` el 2026-12-14
/// (`AsesorTallaServicio.recomendar`). Si el contrato cambia, se vuelven a capturar.
library;

const String _guiaVestidos = '''{"id_categoria": 3, "categoria": "Vestidos", "filas": [
  {"id_talla": 7, "codigo": "36", "busto": [80, 85], "cintura": [60, 65], "cadera": [86, 91]},
  {"id_talla": 8, "codigo": "38", "busto": [86, 91], "cintura": [66, 71], "cadera": [92, 97]},
  {"id_talla": 9, "codigo": "40", "busto": [92, 97], "cintura": [72, 77], "cadera": [98, 103]}]}''';

const String asesorClienteLiteral = '''{"recomendacion": {"id_talla": 8, "codigo": "38", "confianza": "alta",
  "motivos": ["Según tus medidas y la guía de tallas de Vestidos (3 de tus medidas encajan)"]},
  "sin_recomendacion": null, "guia": $_guiaVestidos, "calce": null}''';

const String asesorVisitanteLiteral =
    '{"recomendacion": null, "sin_recomendacion": "SIN_SESION", "guia": $_guiaVestidos, "calce": null}';

const String asesorSinDatosLiteral =
    '{"recomendacion": null, "sin_recomendacion": "SIN_DATOS", "guia": null, "calce": null}';

/// Fragmento de `GET /api/v1/perfil` con las medidas (CU04 + CU-I02).
const String perfilConMedidasLiteral =
    '{"id_usuario": 7, "email": "madame.perfil@fashionstore.com", "altura_cm": null, "busto_cm": 90, '
    '"cintura_cm": 70, "cadera_cm": 96}';
