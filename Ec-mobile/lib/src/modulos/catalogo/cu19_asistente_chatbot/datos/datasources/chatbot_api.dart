import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:ec_mobile/api_config.dart';
import '../modelos/chatbot_dto.dart';
import '../../../../../core/cliente_http_api.dart';

class ChatbotException implements Exception {
  final String mensaje;
  final int? codigoHttp;

  const ChatbotException(this.mensaje, {this.codigoHttp});

  @override
  String toString() => mensaje;
}

abstract class ChatbotApi {
  Future<RespuestaChatbotDto> enviarMensaje(
    MensajeChatbotPeticion peticion, {
    String? token,
  });
}

class ChatbotApiImpl implements ChatbotApi {
  final http.Client _client;

  ChatbotApiImpl({http.Client? client}) : _client = client ?? ClienteHttpApi();

  List<String> _obtenerEndpointsCandidatos() {
    final urls = <String>[];
    final base = ApiConfig.baseUrl.trim().replaceAll(RegExp(r'/+$'), '');
    urls.add('$base/api/v1/asistente/chat');

    // Si la URL base apunta a Render u otro servidor remoto que aún no tiene desplegado CU19,
    // añadimos candidatos locales (emulador Android, localhost para web/desktop y LAN Wi-Fi).
    if (base.contains('onrender.com') || base.contains('render.com')) {
      urls.add('http://10.0.2.2:8000/api/v1/asistente/chat');
      urls.add('http://localhost:8000/api/v1/asistente/chat');
      urls.add('http://127.0.0.1:8000/api/v1/asistente/chat');
    }
    return urls;
  }

  @override
  Future<RespuestaChatbotDto> enviarMensaje(
    MensajeChatbotPeticion peticion, {
    String? token,
  }) async {
    final cabeceras = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
    };

    final bodyJson = jsonEncode(peticion.toJson());
    final candidatos = _obtenerEndpointsCandidatos();

    for (int i = 0; i < candidatos.length; i++) {
      final endpoint = candidatos[i];
      try {
        final uri = Uri.parse(endpoint);
        final respuesta = await _client
            .post(
              uri,
              headers: cabeceras,
              body: bodyJson,
            )
            .timeout(const Duration(seconds: 12));

        if (respuesta.statusCode == 200) {
          final decoded = jsonDecode(utf8.decode(respuesta.bodyBytes))
              as Map<String, dynamic>;
          return RespuestaChatbotDto.fromJson(decoded);
        } else if (respuesta.statusCode == 404 && i < candidatos.length - 1) {
          // Si el servidor remoto (Render) no tiene la ruta desplegada aún, intentar siguiente candidato
          continue;
        }
      } catch (_) {
        // En caso de fallo de red en este endpoint, intentar siguiente si existe
        if (i < candidatos.length - 1) {
          continue;
        }
      }
    }

    // Pulido 1 (D9): sin servidor no se inventan respuestas, prendas ni sucursales.
    throw const ChatbotException('No pude conectar con el asistente. Vuelve a intentarlo en un momento.');
  }

}
