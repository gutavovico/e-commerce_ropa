import 'dart:typed_data';

import '../datos/modelos/busqueda_visual_dto.dart';

/// Error del contrato de CU-I01, con el `detail` legible y el `code` del backend.
class BusquedaVisualExcepcion implements Exception {
  final String mensaje;
  final String? codigo;
  final int? statusCode;

  const BusquedaVisualExcepcion(this.mensaje, {this.codigo, this.statusCode});

  @override
  String toString() => mensaje;
}

/// Contrato de la búsqueda visual que consume la presentación (CU-I01).
abstract class BusquedaVisualRepositorio {
  Future<EstadoBusquedaVisualDto> estado({String? token});

  Future<BusquedaVisualRespuestaDto> buscar(Uint8List foto, String nombreArchivo, {String? token});
}
