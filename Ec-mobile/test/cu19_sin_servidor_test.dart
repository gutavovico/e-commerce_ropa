// Pulido 1 · D9: sin servidor, el asistente no inventa respuestas, prendas ni sucursales.
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:ec_mobile/src/modulos/catalogo/cu19_asistente_chatbot/datos/datasources/chatbot_api.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu19_asistente_chatbot/datos/modelos/chatbot_dto.dart';

void main() {
  test('si ningún servidor responde, lanza ChatbotException en vez de una respuesta inventada', () async {
    final api = ChatbotApiImpl(client: MockClient((_) async => http.Response('', 503)));
    await expectLater(
      api.enviarMensaje(const MensajeChatbotPeticion(mensaje: '¿Dónde están las tiendas?')),
      throwsA(isA<ChatbotException>().having(
        (e) => e.mensaje,
        'mensaje',
        'No pude conectar con el asistente. Vuelve a intentarlo en un momento.',
      )),
    );
  });
}
