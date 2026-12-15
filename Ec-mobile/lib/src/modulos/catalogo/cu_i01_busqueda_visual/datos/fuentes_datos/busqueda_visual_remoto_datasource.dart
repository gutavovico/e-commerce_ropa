import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'package:ec_mobile/api_config.dart';
import 'package:ec_mobile/src/core/cliente_http_api.dart';
import 'package:ec_mobile/src/core/sesion_manager.dart';

import '../../dominio/busqueda_visual_repositorio.dart';
import '../modelos/busqueda_visual_dto.dart';

/// Datasource HTTP de CU-I01. Usa `ClienteHttpApi`, que añade `X-Tenant` con la tienda elegida
/// (también a la petición multipart). La búsqueda admite visitante: el token es opcional.
class BusquedaVisualRemotoDatasource implements BusquedaVisualRepositorio {
  final http.Client _client;

  BusquedaVisualRemotoDatasource({http.Client? client}) : _client = client ?? ClienteHttpApi();

  Uri _uri(String ruta) => Uri.parse('${ApiConfig.baseUrl}/api/v1/busqueda-visual$ruta');

  Map<String, String> _cabeceras(String? token) => {
        'Accept': 'application/json',
        if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
      };

  @override
  Future<EstadoBusquedaVisualDto> estado({String? token}) async {
    try {
      final respuesta = await _client
          .get(_uri('/estado'), headers: _cabeceras(token))
          .timeout(const Duration(seconds: 15));
      if (respuesta.statusCode == 200) {
        return EstadoBusquedaVisualDto.fromJson(_json(respuesta.bodyBytes));
      }
    } catch (_) {
      // Sin red o servidor caído: la opción simplemente no se ofrece.
    }
    return const EstadoBusquedaVisualDto(disponible: false);
  }

  @override
  Future<BusquedaVisualRespuestaDto> buscar(Uint8List foto, String nombreArchivo, {String? token}) async {
    final peticion = http.MultipartRequest('POST', _uri(''))
      ..headers.addAll(_cabeceras(token))
      ..fields['canal'] = 'movil'
      ..files.add(http.MultipartFile.fromBytes('foto', foto, filename: nombreArchivo));

    final http.Response respuesta;
    try {
      // Hasta 15 s de IA en el servidor, más la subida.
      respuesta = await http.Response.fromStream(
        await _client.send(peticion).timeout(const Duration(seconds: 45)),
      );
    } on TimeoutException {
      throw const BusquedaVisualExcepcion('La búsqueda tardó demasiado. Inténtalo de nuevo.');
    } catch (_) {
      throw const BusquedaVisualExcepcion('No hay conexión con el servidor. Revisa tu red e inténtalo de nuevo.');
    }

    final cuerpo = _jsonSeguro(respuesta.bodyBytes);
    if (respuesta.statusCode == 200 && cuerpo != null) {
      return BusquedaVisualRespuestaDto.fromJson(cuerpo);
    }
    final detalle = cuerpo?['detail'];
    final mensaje = detalle is String && detalle.isNotEmpty
        ? detalle
        : 'No pudimos completar la búsqueda por foto. Inténtalo de nuevo.';
    if (respuesta.statusCode == 401) {
      SesionManager.instancia.notificarSesionExpirada(mensaje: mensaje);
    }
    throw BusquedaVisualExcepcion(
      mensaje,
      codigo: cuerpo?['code'] as String?,
      statusCode: respuesta.statusCode,
    );
  }

  static Map<String, dynamic> _json(List<int> bytes) => jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>;

  static Map<String, dynamic>? _jsonSeguro(List<int> bytes) {
    try {
      return _json(bytes);
    } catch (_) {
      return null;
    }
  }
}
