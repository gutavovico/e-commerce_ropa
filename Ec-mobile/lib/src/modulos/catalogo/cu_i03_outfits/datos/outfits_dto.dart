/// CU-I03 · Outfits «Completa el look». DTO de `GET /api/v1/outfits/productos/{id}`
/// (`.specs/changes/CU-I03-outfits/plan.md`). Los importes llegan como cadena (`Decimal`).
library;

int _entero(Object? v) => v is num ? v.toInt() : int.tryParse('${v ?? ''}') ?? 0;
int? _enteroONulo(Object? v) => v == null ? null : (v is num ? v.toInt() : int.tryParse('$v'));
String? _texto(Object? v) => v is String && v.isNotEmpty ? v : null;

const Map<String, String> textoRolOutfit = {
  'superior': 'Parte de arriba',
  'inferior': 'Parte de abajo',
  'completa': 'Pieza completa',
  'abrigo': 'Abrigo',
  'accesorio': 'Accesorio',
};

class VarianteLookDto {
  final int idVariante;
  final int idTalla;
  final String talla;
  final String color;
  final bool disponible;

  const VarianteLookDto({
    required this.idVariante,
    required this.idTalla,
    required this.talla,
    required this.color,
    required this.disponible,
  });

  factory VarianteLookDto.fromJson(Map<String, dynamic> j) => VarianteLookDto(
        idVariante: _entero(j['id_variante']),
        idTalla: _entero(j['id_talla']),
        talla: _texto(j['talla']) ?? '',
        color: _texto(j['color']) ?? '',
        disponible: j['disponible'] == true,
      );
}

class PrendaLookDto {
  final int idProducto;
  final String nombre;
  final String precio;
  final String? imagenUrl;
  final String rol;
  final List<VarianteLookDto> variantes;
  final int? idTallaRecomendada;

  const PrendaLookDto({
    required this.idProducto,
    required this.nombre,
    required this.precio,
    this.imagenUrl,
    required this.rol,
    this.variantes = const [],
    this.idTallaRecomendada,
  });

  factory PrendaLookDto.fromJson(Map<String, dynamic> j) => PrendaLookDto(
        idProducto: _entero(j['id_producto']),
        nombre: _texto(j['nombre']) ?? '',
        precio: '${j['precio'] ?? ''}',
        imagenUrl: _texto(j['imagen_url']),
        rol: _texto(j['rol']) ?? '',
        variantes: (j['variantes'] as List? ?? const [])
            .whereType<Map<String, dynamic>>()
            .map(VarianteLookDto.fromJson)
            .toList(growable: false),
        idTallaRecomendada: _enteroONulo(j['id_talla_recomendada']),
      );

  List<VarianteLookDto> get disponibles => variantes.where((v) => v.disponible).toList(growable: false);

  /// O7: la variante disponible de la talla recomendada (CU-I02) o, si no, la primera disponible.
  VarianteLookDto? get variantePorDefecto {
    final d = disponibles;
    for (final v in d) {
      if (v.idTalla == idTallaRecomendada) return v;
    }
    return d.isEmpty ? null : d.first;
  }
}

class LookDto {
  final int? idLook;
  final bool curado;
  final String? nombre;
  final List<String> motivos;
  final String total;
  final String moneda;
  final List<PrendaLookDto> prendas;

  const LookDto({
    this.idLook,
    this.curado = false,
    this.nombre,
    this.motivos = const [],
    required this.total,
    required this.moneda,
    this.prendas = const [],
  });

  factory LookDto.fromJson(Map<String, dynamic> j) => LookDto(
        idLook: _enteroONulo(j['id_look']),
        curado: j['curado'] == true,
        nombre: _texto(j['nombre']),
        motivos: (j['motivos'] as List? ?? const []).whereType<String>().toList(growable: false),
        total: '${j['total'] ?? ''}',
        moneda: _texto(j['moneda']) ?? '',
        prendas: (j['prendas'] as List? ?? const [])
            .whereType<Map<String, dynamic>>()
            .map(PrendaLookDto.fromJson)
            .toList(growable: false),
      );

  static List<LookDto> listaDesdeJson(Map<String, dynamic> j) => (j['looks'] as List? ?? const [])
      .whereType<Map<String, dynamic>>()
      .map(LookDto.fromJson)
      .toList(growable: false);
}
