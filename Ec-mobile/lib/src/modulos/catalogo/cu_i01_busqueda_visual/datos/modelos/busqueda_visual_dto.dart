/// CU-I01 · Búsqueda visual por foto. DTO del contrato `/api/v1/busqueda-visual`
/// (`.specs/changes/CU-I01-busqueda-visual/plan.md`). El precio llega como cadena (`Decimal`).
library;

String? _texto(Object? valor) => valor is String && valor.isNotEmpty ? valor : null;

int _entero(Object? valor) => valor is num ? valor.toInt() : int.tryParse('${valor ?? ''}') ?? 0;

List<String> _lista(Object? valor) =>
    valor is List ? valor.whereType<String>().toList(growable: false) : const [];

class AtributosVisualesDto {
  final String? tipoPrenda;
  final String? colorDominante;
  final List<String> coloresSecundarios;
  final String? estampado;
  final String? largo;
  final String? silueta;
  final String? manga;
  final String? escote;
  final String? tejido;

  const AtributosVisualesDto({
    this.tipoPrenda,
    this.colorDominante,
    this.coloresSecundarios = const [],
    this.estampado,
    this.largo,
    this.silueta,
    this.manga,
    this.escote,
    this.tejido,
  });

  factory AtributosVisualesDto.fromJson(Map<String, dynamic> json) => AtributosVisualesDto(
        tipoPrenda: _texto(json['tipo_prenda']),
        colorDominante: _texto(json['color_dominante']),
        coloresSecundarios: _lista(json['colores_secundarios']),
        estampado: _texto(json['estampado']),
        largo: _texto(json['largo']),
        silueta: _texto(json['silueta']),
        manga: _texto(json['manga']),
        escote: _texto(json['escote']),
        tejido: _texto(json['tejido']),
      );

  /// Valores reconocidos en el orden del vocabulario, como se muestran («sin_manga» → «sin manga»).
  List<String> get chips => [tipoPrenda, colorDominante, estampado, largo, silueta, manga, escote, tejido]
      .whereType<String>()
      .where((v) => v != 'no_aplica')
      .map(textoValorVisual)
      .toList(growable: false);

  /// AC-4: texto para la búsqueda por texto cuando no hubo coincidencias (tipo, color, estampado útil).
  String get textoParaBuscar => [tipoPrenda, colorDominante, estampado]
      .whereType<String>()
      .where((v) => v != 'otro' && v != 'liso')
      .map(textoValorVisual)
      .join(' ');
}

const Map<String, String> _textoValor = {
  'pantalon': 'pantalón',
  'sueter': 'suéter',
  'marron': 'marrón',
  'geometrico': 'geométrico',
  'evase': 'evasé',
  'sin_manga': 'sin manga',
  'tres_cuartos': 'tres cuartos',
  'cuello_camisa': 'cuello camisa',
  'no_aplica': 'no aplica',
  'seda_satin': 'seda / satén',
  'algodon': 'algodón',
  'v': 'en V',
};

String textoValorVisual(String valor) => _textoValor[valor] ?? valor.replaceAll('_', ' ');

const Map<String, String> nombreAtributoVisual = {
  'tipo_prenda': 'tipo',
  'color_dominante': 'color',
  'estampado': 'estampado',
  'largo': 'largo',
  'silueta': 'silueta',
  'manga': 'manga',
  'escote': 'escote',
  'tejido': 'tejido',
};

class SucursalStockDto {
  final int idSucursal;
  final String nombre;
  final int cantidad;

  const SucursalStockDto({required this.idSucursal, required this.nombre, required this.cantidad});

  factory SucursalStockDto.fromJson(Map<String, dynamic> json) => SucursalStockDto(
        idSucursal: _entero(json['id_sucursal']),
        nombre: _texto(json['nombre']) ?? '',
        cantidad: _entero(json['cantidad']),
      );
}

class ResultadoVisualDto {
  final int idProducto;
  final String nombre;
  final String precio;
  final String moneda;
  final String? imagenUrl;
  final int puntuacion;
  final List<String> coincidencias;
  final bool disponible;
  final List<SucursalStockDto> sucursales;

  const ResultadoVisualDto({
    required this.idProducto,
    required this.nombre,
    required this.precio,
    required this.moneda,
    this.imagenUrl,
    required this.puntuacion,
    this.coincidencias = const [],
    required this.disponible,
    this.sucursales = const [],
  });

  factory ResultadoVisualDto.fromJson(Map<String, dynamic> json) => ResultadoVisualDto(
        idProducto: _entero(json['id_producto']),
        nombre: _texto(json['nombre']) ?? '',
        precio: '${json['precio'] ?? ''}',
        moneda: _texto(json['moneda']) ?? '',
        imagenUrl: _texto(json['imagen_url']),
        puntuacion: _entero(json['puntuacion']),
        coincidencias: _lista(json['coincidencias']),
        disponible: json['disponible'] == true,
        sucursales: (json['sucursales'] as List? ?? const [])
            .whereType<Map<String, dynamic>>()
            .map(SucursalStockDto.fromJson)
            .toList(growable: false),
      );

  int get stockTotal => sucursales.fold(0, (total, s) => total + s.cantidad);

  String get textoCoincidencias =>
      coincidencias.map((c) => nombreAtributoVisual[c] ?? c).join(', ');
}

class BusquedaVisualRespuestaDto {
  final AtributosVisualesDto atributosReconocidos;
  final List<ResultadoVisualDto> resultados;

  const BusquedaVisualRespuestaDto({required this.atributosReconocidos, this.resultados = const []});

  factory BusquedaVisualRespuestaDto.fromJson(Map<String, dynamic> json) => BusquedaVisualRespuestaDto(
        atributosReconocidos: AtributosVisualesDto.fromJson(
          json['atributos_reconocidos'] as Map<String, dynamic>? ?? const {},
        ),
        resultados: (json['resultados'] as List? ?? const [])
            .whereType<Map<String, dynamic>>()
            .map(ResultadoVisualDto.fromJson)
            .toList(growable: false),
      );
}

class EstadoBusquedaVisualDto {
  final bool disponible;
  final String? motivo;

  const EstadoBusquedaVisualDto({required this.disponible, this.motivo});

  factory EstadoBusquedaVisualDto.fromJson(Map<String, dynamic> json) =>
      EstadoBusquedaVisualDto(disponible: json['disponible'] == true, motivo: _texto(json['motivo']));
}
