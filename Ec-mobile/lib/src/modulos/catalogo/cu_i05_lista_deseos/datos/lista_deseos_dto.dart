/// CU-I05 · DTO de `/api/v1/lista-deseos`. Los importes llegan como cadena (FastAPI serializa Decimal).
class DeseoDto {
  final int idProducto;
  final String nombre;
  final String? imagenUrl;
  final int? idTalla;
  final String? talla;
  final String precioReferencia;
  final String precioActual;
  final String moneda;
  final bool conStock;
  final bool alertas;

  const DeseoDto({
    required this.idProducto,
    required this.nombre,
    this.imagenUrl,
    this.idTalla,
    this.talla,
    required this.precioReferencia,
    required this.precioActual,
    required this.moneda,
    required this.conStock,
    required this.alertas,
  });

  factory DeseoDto.fromJson(Map<String, dynamic> j) => DeseoDto(
        idProducto: (j['id_producto'] as num).toInt(),
        nombre: j['nombre'] as String? ?? '',
        imagenUrl: j['imagen_url'] as String?,
        idTalla: (j['id_talla'] as num?)?.toInt(),
        talla: j['talla'] as String?,
        precioReferencia: '${j['precio_referencia'] ?? '0'}',
        precioActual: '${j['precio_actual'] ?? '0'}',
        moneda: j['moneda'] as String? ?? 'BOB',
        conStock: j['con_stock'] as bool? ?? false,
        alertas: j['alertas'] as bool? ?? true,
      );

  /// Bajó respecto al precio con que se guardó (solo para mostrarlo; no se calculan importes).
  bool get bajoDePrecio =>
      (double.tryParse(precioActual) ?? 0) < (double.tryParse(precioReferencia) ?? 0);

  DeseoDto conAlertas(bool valor) => DeseoDto(
        idProducto: idProducto, nombre: nombre, imagenUrl: imagenUrl, idTalla: idTalla, talla: talla,
        precioReferencia: precioReferencia, precioActual: precioActual, moneda: moneda, conStock: conStock,
        alertas: valor,
      );
}

class ListaDeseosDto {
  final bool alertasActivas;
  final List<DeseoDto> items;
  const ListaDeseosDto({required this.alertasActivas, required this.items});

  factory ListaDeseosDto.fromJson(Map<String, dynamic> j) => ListaDeseosDto(
        alertasActivas: j['alertas_activas'] as bool? ?? true,
        items: (j['items'] as List? ?? const [])
            .map((e) => DeseoDto.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}
