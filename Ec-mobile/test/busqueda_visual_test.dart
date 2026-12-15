// CU-I01 · T-18: DTO, datasource multipart y BLoC de la búsqueda visual por foto.
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/datos/fuentes_datos/busqueda_visual_remoto_datasource.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/datos/modelos/busqueda_visual_dto.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/dominio/busqueda_visual_repositorio.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/presentacion/bloc/busqueda_visual_bloc.dart';

import 'mocks/mock_busqueda_visual.dart';

final Uint8List _foto = Uint8List.fromList([0xFF, 0xD8, 0xFF, 0xE0, 1, 2, 3]);

http.Response _respuesta(String cuerpo, int status) =>
    http.Response.bytes(utf8.encode(cuerpo), status, headers: {'content-type': 'application/json'});

class _RepositorioFalso implements BusquedaVisualRepositorio {
  Object? error;
  int llamadas = 0;
  String? tokenRecibido;

  @override
  Future<EstadoBusquedaVisualDto> estado({String? token}) async => const EstadoBusquedaVisualDto(disponible: true);

  @override
  Future<BusquedaVisualRespuestaDto> buscar(Uint8List foto, String nombreArchivo, {String? token}) async {
    llamadas++;
    tokenRecibido = token;
    if (error != null) throw error!;
    return BusquedaVisualRespuestaDto.fromJson(jsonDecode(respuestaBusquedaVisualLiteral) as Map<String, dynamic>);
  }
}

void main() {
  group('DTO con el payload literal del backend', () {
    final dto = BusquedaVisualRespuestaDto.fromJson(
      jsonDecode(respuestaBusquedaVisualLiteral) as Map<String, dynamic>,
    );

    test('AC-1/AC-2: atributos, resultados, precio como cadena y stock', () {
      expect(dto.atributosReconocidos.tipoPrenda, 'camiseta');
      expect(dto.atributosReconocidos.coloresSecundarios, ['blanco']);
      expect(dto.resultados, hasLength(2));
      final primero = dto.resultados.first;
      expect(primero.idProducto, 13);
      expect(primero.precio, '240.00');
      expect(primero.moneda, 'BOB');
      expect(primero.puntuacion, 100);
      expect(primero.disponible, isTrue);
      expect(primero.stockTotal, 18);
      expect(dto.resultados[1].textoCoincidencias, 'tipo, estampado, manga, escote, tejido');
    });

    test('chips legibles y texto sugerido para AC-4', () {
      expect(dto.atributosReconocidos.chips,
          ['camiseta', 'negro', 'otro', 'corto', 'holgada', 'corta', 'redondo', 'algodón']);
      expect(dto.atributosReconocidos.textoParaBuscar, 'camiseta negro');
    });

    test('tolera precio numérico y campos ausentes', () {
      final r = ResultadoVisualDto.fromJson({'id_producto': '7', 'precio': 99.5, 'puntuacion': 41});
      expect(r.idProducto, 7);
      expect(r.precio, '99.5');
      expect(r.sucursales, isEmpty);
      expect(r.disponible, isFalse);
    });
  });

  group('Datasource remoto', () {
    test('envía multipart con canal movil, la foto y el token', () async {
      late http.BaseRequest enviada;
      late String cuerpo;
      final cliente = MockClient((peticion) async {
        enviada = peticion;
        cuerpo = latin1.decode(peticion.bodyBytes);
        return _respuesta(respuestaBusquedaVisualLiteral, 200);
      });
      final r = await BusquedaVisualRemotoDatasource(client: cliente).buscar(_foto, 'foto.jpg', token: 'tk');

      expect(enviada.method, 'POST');
      expect(enviada.url.path, '/api/v1/busqueda-visual');
      expect(enviada.headers['Authorization'], 'Bearer tk');
      expect(enviada.headers['content-type'], startsWith('multipart/form-data'));
      expect(cuerpo, contains('name="canal"'));
      expect(cuerpo, contains('movil'));
      expect(cuerpo, contains('name="foto"; filename="foto.jpg"'));
      expect(r.resultados.first.nombre, 'Top lencero en lino y seda Milano');
    });

    test('visitante: sin cabecera Authorization', () async {
      late http.BaseRequest enviada;
      final cliente = MockClient((p) async {
        enviada = p;
        return _respuesta(respuestaBusquedaVisualLiteral, 200);
      });
      await BusquedaVisualRemotoDatasource(client: cliente).buscar(_foto, 'f.jpg');
      expect(enviada.headers.containsKey('Authorization'), isFalse);
    });

    test('AC-3: traduce el error del backend con su detail y code', () async {
      final cliente = MockClient((_) async => _respuesta(errorPrendaNoReconocidaLiteral, 422));
      expect(
        () => BusquedaVisualRemotoDatasource(client: cliente).buscar(_foto, 'f.jpg'),
        throwsA(isA<BusquedaVisualExcepcion>()
            .having((e) => e.codigo, 'codigo', 'PRENDA_NO_RECONOCIDA')
            .having((e) => e.statusCode, 'status', 422)
            .having((e) => e.mensaje, 'mensaje', startsWith('No reconocimos una prenda'))),
      );
    });

    test('estado: sin red no ofrece la opción', () async {
      final cliente = MockClient((_) async => throw http.ClientException('sin red'));
      final estado = await BusquedaVisualRemotoDatasource(client: cliente).estado();
      expect(estado.disponible, isFalse);
    });

    test('AC-7: estado PLAN', () async {
      final cliente = MockClient((_) async => _respuesta('{"disponible": false, "motivo": "PLAN"}', 200));
      final estado = await BusquedaVisualRemotoDatasource(client: cliente).estado();
      expect(estado.disponible, isFalse);
      expect(estado.motivo, 'PLAN');
    });
  });

  group('BLoC', () {
    test('busca y emite resultados, pasando el token', () async {
      final repo = _RepositorioFalso();
      final bloc = BusquedaVisualBloc(repositorio: repo, token: 'tk');
      final estados = <BusquedaVisualEstado>[];
      bloc.addListener(() => estados.add(bloc.estado));

      await bloc.buscar(_foto, 'f.jpg');

      expect(estados.first, isA<BusquedaVisualBuscando>());
      expect(bloc.estado, isA<BusquedaVisualResultados>());
      expect(repo.tokenRecibido, 'tk');
    });

    test('AC-5: una foto de más de 5 MB no se envía', () async {
      final repo = _RepositorioFalso();
      final bloc = BusquedaVisualBloc(repositorio: repo);
      await bloc.buscar(Uint8List(maxBytesFotoVisual + 1), 'grande.jpg');
      expect(bloc.estado, isA<BusquedaVisualError>());
      expect(repo.llamadas, 0);
    });

    test('AC-6/AC-10: el error del contrato llega a la pantalla', () async {
      final repo = _RepositorioFalso()
        ..error = const BusquedaVisualExcepcion('Espera un minuto.', codigo: 'DEMASIADAS_BUSQUEDAS', statusCode: 429);
      final bloc = BusquedaVisualBloc(repositorio: repo);
      await bloc.buscar(_foto, 'f.jpg');
      final estado = bloc.estado as BusquedaVisualError;
      expect(estado.mensaje, 'Espera un minuto.');
      expect(estado.codigo, 'DEMASIADAS_BUSQUEDAS');
    });

    test('no emite después de dispose', () async {
      final bloc = BusquedaVisualBloc(repositorio: _RepositorioFalso());
      final futuro = bloc.buscar(_foto, 'f.jpg');
      bloc.dispose();
      await futuro; // no lanza "used after being disposed"
    });
  });
}
