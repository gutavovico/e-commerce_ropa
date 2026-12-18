import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:ec_mobile/api_config.dart';
import 'package:ec_mobile/src/core/cliente_http_api.dart';
import 'package:ec_mobile/src/core/sesion_manager.dart';

import '../../dominio/asesor_talla_repositorio.dart';
import '../modelos/asesor_talla_dto.dart';

/// Datasource HTTP de CU-I02. `ClienteHttpApi` añade `X-Tenant` con la tienda elegida.
/// Las medidas viven en el perfil del cliente (CU04): `GET/PATCH /api/v1/perfil` y `DELETE /api/v1/perfil/medidas`.
class AsesorTallaRemotoDatasource implements AsesorTallaRepositorio {
  final http.Client _client;

  AsesorTallaRemotoDatasource({http.Client? client}) : _client = client ?? ClienteHttpApi();

  Map<String, String> _cabeceras(String? token, {bool json = false}) => {
        'Accept': 'application/json',
        if (json) 'Content-Type': 'application/json',
        if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
      };

  @override
  Future<AsesorTallaDto> recomendar(int idProducto, {String? token}) async {
    final r = await _enviar(() => _client.get(
          Uri.parse('${ApiConfig.baseUrl}/api/v1/asesor-talla/productos/$idProducto'),
          headers: _cabeceras(token),
        ));
    return AsesorTallaDto.fromJson(r);
  }

  @override
  Future<MedidasClienteDto> obtenerMedidas(String token) async {
    final r = await _enviar(() => _client.get(Uri.parse('${ApiConfig.baseUrl}/api/v1/perfil'), headers: _cabeceras(token)));
    return MedidasClienteDto.fromJson(r);
  }

  @override
  Future<MedidasClienteDto> guardarMedidas(String token, MedidasClienteDto medidas) async {
    final r = await _enviar(() => _client.patch(
          Uri.parse('${ApiConfig.baseUrl}/api/v1/perfil'),
          headers: _cabeceras(token, json: true),
          body: jsonEncode(medidas.toJson()),
        ));
    return MedidasClienteDto.fromJson(r);
  }

  @override
  Future<void> borrarMedidas(String token) async {
    await _enviar(
      () => _client.delete(Uri.parse('${ApiConfig.baseUrl}/api/v1/perfil/medidas'), headers: _cabeceras(token)),
      sinCuerpo: true,
    );
  }

  Future<Map<String, dynamic>> _enviar(Future<http.Response> Function() peticion, {bool sinCuerpo = false}) async {
    final http.Response respuesta;
    try {
      respuesta = await peticion().timeout(const Duration(seconds: 20));
    } catch (_) {
      throw const AsesorTallaExcepcion('No hay conexión con el servidor.');
    }
    Map<String, dynamic>? cuerpo;
    try {
      if (respuesta.bodyBytes.isNotEmpty) {
        cuerpo = jsonDecode(utf8.decode(respuesta.bodyBytes)) as Map<String, dynamic>;
      }
    } catch (_) {
      cuerpo = null;
    }
    if (respuesta.statusCode >= 200 && respuesta.statusCode < 300) {
      if (sinCuerpo) return const {};
      if (cuerpo != null) return cuerpo;
    }
    final detalle = cuerpo?['detail'];
    final mensaje = detalle is String && detalle.isNotEmpty
        ? detalle
        : detalle is List && detalle.isNotEmpty && detalle.first is Map && (detalle.first as Map)['msg'] is String
            ? ((detalle.first as Map)['msg'] as String).replaceFirst('Value error, ', '')
            : 'No se pudo completar la operación.';
    if (respuesta.statusCode == 401) {
      SesionManager.instancia.notificarSesionExpirada(mensaje: mensaje);
    }
    throw AsesorTallaExcepcion(mensaje, statusCode: respuesta.statusCode);
  }
}
