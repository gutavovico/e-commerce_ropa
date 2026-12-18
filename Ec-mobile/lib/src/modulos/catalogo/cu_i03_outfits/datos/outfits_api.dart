import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:ec_mobile/api_config.dart';
import 'package:ec_mobile/src/core/cliente_http_api.dart';

import 'outfits_dto.dart';

/// Contrato de CU-I03 para la presentación.
abstract class OutfitsApi {
  Future<List<LookDto>> looksDe(int idProducto, {String? token});
}

/// Datasource HTTP de CU-I03. `ClienteHttpApi` añade `X-Tenant`; el token es opcional (visitante).
class OutfitsApiImpl implements OutfitsApi {
  final http.Client _client;

  OutfitsApiImpl({http.Client? client}) : _client = client ?? ClienteHttpApi();

  @override
  Future<List<LookDto>> looksDe(int idProducto, {String? token}) async {
    final respuesta = await _client.get(
      Uri.parse('${ApiConfig.baseUrl}/api/v1/outfits/productos/$idProducto'),
      headers: {
        'Accept': 'application/json',
        if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
      },
    ).timeout(const Duration(seconds: 20));
    if (respuesta.statusCode != 200) {
      throw Exception('HTTP ${respuesta.statusCode}');
    }
    return LookDto.listaDesdeJson(jsonDecode(utf8.decode(respuesta.bodyBytes)) as Map<String, dynamic>);
  }
}
