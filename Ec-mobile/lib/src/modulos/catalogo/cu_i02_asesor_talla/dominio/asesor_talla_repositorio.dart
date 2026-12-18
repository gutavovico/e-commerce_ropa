import '../datos/modelos/asesor_talla_dto.dart';

/// Error del contrato de CU-I02 con el `detail` legible del backend.
class AsesorTallaExcepcion implements Exception {
  final String mensaje;
  final int? statusCode;

  const AsesorTallaExcepcion(this.mensaje, {this.statusCode});

  @override
  String toString() => mensaje;
}

/// Contrato que consume la presentación de CU-I02.
abstract class AsesorTallaRepositorio {
  Future<AsesorTallaDto> recomendar(int idProducto, {String? token});

  Future<MedidasClienteDto> obtenerMedidas(String token);

  Future<MedidasClienteDto> guardarMedidas(String token, MedidasClienteDto medidas);

  Future<void> borrarMedidas(String token);
}
