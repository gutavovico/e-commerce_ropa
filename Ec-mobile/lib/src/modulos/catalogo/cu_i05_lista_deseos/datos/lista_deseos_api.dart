import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:ec_mobile/api_config.dart';
import 'package:ec_mobile/src/core/cliente_http_api.dart';

import 'lista_deseos_dto.dart';

/// Error de la lista con el texto del backend (`detail`).
class ListaDeseosException implements Exception {
  final String mensaje;
  final int? codigoHttp;
  const ListaDeseosException(this.mensaje, {this.codigoHttp});
  @override
  String toString() => mensaje;
}

abstract class ListaDeseosApi {
  Future<List<int>> ids({required String token});
  Future<ListaDeseosDto> lista({required String token});
  Future<DeseoDto> guardar(int idProducto, {int? idTalla, required String token});
  Future<void> quitar(int idProducto, {required String token});
  Future<DeseoDto> alertas(int idProducto, bool alertas, {required String token});
  Future<bool> alertasTodas(bool alertas, {required String token});
}

/// Datasource HTTP de CU-I05. `ClienteHttpApi` añade `X-Tenant` (la tienda elegida).
class ListaDeseosApiImpl implements ListaDeseosApi {
  final http.Client _client;
  ListaDeseosApiImpl({http.Client? client}) : _client = client ?? ClienteHttpApi();

  String get _base => '${ApiConfig.baseUrl}/api/v1/lista-deseos';

  Map<String, String> _cabeceras(String token) => {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      };

  dynamic _cuerpo(http.Response r) {
    if (r.statusCode >= 200 && r.statusCode < 300) {
      return r.bodyBytes.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    }
    String mensaje = 'No se pudo actualizar tu lista de deseos.';
    try {
      final detalle = (jsonDecode(utf8.decode(r.bodyBytes)) as Map<String, dynamic>)['detail'];
      if (detalle is String && detalle.isNotEmpty) mensaje = detalle;
    } catch (_) {}
    throw ListaDeseosException(mensaje, codigoHttp: r.statusCode);
  }

  @override
  Future<List<int>> ids({required String token}) async {
    final r = await _client.get(Uri.parse('$_base/ids'), headers: _cabeceras(token)).timeout(const Duration(seconds: 20));
    return (_cuerpo(r) as List).map((e) => (e as num).toInt()).toList();
  }

  @override
  Future<ListaDeseosDto> lista({required String token}) async {
    final r = await _client.get(Uri.parse(_base), headers: _cabeceras(token)).timeout(const Duration(seconds: 20));
    return ListaDeseosDto.fromJson(_cuerpo(r) as Map<String, dynamic>);
  }

  @override
  Future<DeseoDto> guardar(int idProducto, {int? idTalla, required String token}) async {
    final r = await _client
        .put(Uri.parse('$_base/$idProducto'), headers: _cabeceras(token), body: jsonEncode({'id_talla': idTalla}))
        .timeout(const Duration(seconds: 20));
    return DeseoDto.fromJson(_cuerpo(r) as Map<String, dynamic>);
  }

  @override
  Future<void> quitar(int idProducto, {required String token}) async {
    final r = await _client.delete(Uri.parse('$_base/$idProducto'), headers: _cabeceras(token)).timeout(const Duration(seconds: 20));
    _cuerpo(r);
  }

  @override
  Future<DeseoDto> alertas(int idProducto, bool alertas, {required String token}) async {
    final r = await _client
        .patch(Uri.parse('$_base/$idProducto/alertas'), headers: _cabeceras(token), body: jsonEncode({'alertas': alertas}))
        .timeout(const Duration(seconds: 20));
    return DeseoDto.fromJson(_cuerpo(r) as Map<String, dynamic>);
  }

  @override
  Future<bool> alertasTodas(bool alertas, {required String token}) async {
    final r = await _client
        .patch(Uri.parse('$_base/alertas'), headers: _cabeceras(token), body: jsonEncode({'alertas': alertas}))
        .timeout(const Duration(seconds: 20));
    return (_cuerpo(r) as Map<String, dynamic>)['alertas_activas'] as bool? ?? alertas;
  }
}
