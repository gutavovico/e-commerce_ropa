/// CU-I02 · Asesor de talla. DTO del contrato `/api/v1/asesor-talla`
/// (`.specs/changes/CU-I02-asesor-talla/plan.md`).
library;

int _entero(Object? v) => v is num ? v.toInt() : int.tryParse('${v ?? ''}') ?? 0;

String? _texto(Object? v) => v is String && v.isNotEmpty ? v : null;

List<int>? _rango(Object? v) =>
    v is List && v.length == 2 ? [_entero(v[0]), _entero(v[1])] : null;

const Map<String, String> textoConfianza = {
  'alta': 'confianza alta',
  'media': 'confianza media',
  'baja': 'confianza baja',
};

const Map<String, String> textoCalce = {
  'pequeno': 'Talla pequeño',
  'grande': 'Talla grande',
};

class RecomendacionTallaDto {
  final int idTalla;
  final String codigo;
  final String confianza;
  final List<String> motivos;

  const RecomendacionTallaDto({
    required this.idTalla,
    required this.codigo,
    required this.confianza,
    this.motivos = const [],
  });

  factory RecomendacionTallaDto.fromJson(Map<String, dynamic> json) => RecomendacionTallaDto(
        idTalla: _entero(json['id_talla']),
        codigo: _texto(json['codigo']) ?? '',
        confianza: _texto(json['confianza']) ?? 'baja',
        motivos: (json['motivos'] as List? ?? const []).whereType<String>().toList(growable: false),
      );
}

class FilaGuiaDto {
  final int idTalla;
  final String codigo;
  final List<int>? busto;
  final List<int>? cintura;
  final List<int>? cadera;

  const FilaGuiaDto({required this.idTalla, required this.codigo, this.busto, this.cintura, this.cadera});

  factory FilaGuiaDto.fromJson(Map<String, dynamic> json) => FilaGuiaDto(
        idTalla: _entero(json['id_talla']),
        codigo: _texto(json['codigo']) ?? '',
        busto: _rango(json['busto']),
        cintura: _rango(json['cintura']),
        cadera: _rango(json['cadera']),
      );

  static String textoRango(List<int>? r) => r == null ? '—' : '${r[0]}–${r[1]}';
}

class GuiaTallasDto {
  final int idCategoria;
  final String categoria;
  final List<FilaGuiaDto> filas;

  const GuiaTallasDto({required this.idCategoria, required this.categoria, this.filas = const []});

  factory GuiaTallasDto.fromJson(Map<String, dynamic> json) => GuiaTallasDto(
        idCategoria: _entero(json['id_categoria']),
        categoria: _texto(json['categoria']) ?? '',
        filas: (json['filas'] as List? ?? const [])
            .whereType<Map<String, dynamic>>()
            .map(FilaGuiaDto.fromJson)
            .toList(growable: false),
      );
}

class AsesorTallaDto {
  final RecomendacionTallaDto? recomendacion;
  final String? sinRecomendacion; // SIN_SESION | SIN_DATOS | TALLA_UNICA
  final GuiaTallasDto? guia;
  final String? calce; // pequeno | grande

  const AsesorTallaDto({this.recomendacion, this.sinRecomendacion, this.guia, this.calce});

  factory AsesorTallaDto.fromJson(Map<String, dynamic> json) => AsesorTallaDto(
        recomendacion: json['recomendacion'] is Map<String, dynamic>
            ? RecomendacionTallaDto.fromJson(json['recomendacion'] as Map<String, dynamic>)
            : null,
        sinRecomendacion: _texto(json['sin_recomendacion']),
        guia: json['guia'] is Map<String, dynamic> ? GuiaTallasDto.fromJson(json['guia'] as Map<String, dynamic>) : null,
        calce: _texto(json['calce']),
      );
}

/// Medidas del cliente en cm (CU-I02, AC-6). Todas opcionales.
class MedidasClienteDto {
  final int? alturaCm;
  final int? bustoCm;
  final int? cinturaCm;
  final int? caderaCm;

  const MedidasClienteDto({this.alturaCm, this.bustoCm, this.cinturaCm, this.caderaCm});

  bool get vacias => alturaCm == null && bustoCm == null && cinturaCm == null && caderaCm == null;

  factory MedidasClienteDto.fromJson(Map<String, dynamic> json) {
    int? n(Object? v) => v is num ? v.toInt() : int.tryParse('${v ?? ''}');
    return MedidasClienteDto(
      alturaCm: n(json['altura_cm']),
      bustoCm: n(json['busto_cm']),
      cinturaCm: n(json['cintura_cm']),
      caderaCm: n(json['cadera_cm']),
    );
  }

  /// Solo las medidas escritas (el backend ignora las ausentes).
  Map<String, dynamic> toJson() => {
        if (alturaCm != null) 'altura_cm': alturaCm,
        if (bustoCm != null) 'busto_cm': bustoCm,
        if (cinturaCm != null) 'cintura_cm': cinturaCm,
        if (caderaCm != null) 'cadera_cm': caderaCm,
      };
}
