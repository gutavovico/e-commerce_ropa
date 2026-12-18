// CU-I02 · T-16: DTO, datasource y BLoC del asesor de talla y de las medidas.
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/datos/fuentes_datos/asesor_talla_remoto_datasource.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/datos/modelos/asesor_talla_dto.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/dominio/asesor_talla_repositorio.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/presentacion/bloc/asesor_talla_bloc.dart';

import 'mocks/mock_asesor_talla.dart';

http.Response _r(String cuerpo, int status) =>
    http.Response.bytes(utf8.encode(cuerpo), status, headers: {'content-type': 'application/json'});

class RepoFalso implements AsesorTallaRepositorio {
  Object? error;
  MedidasClienteDto? guardadas;
  bool borradas = false;

  @override
  Future<AsesorTallaDto> recomendar(int idProducto, {String? token}) async {
    if (error != null) throw error!;
    return AsesorTallaDto.fromJson(jsonDecode(asesorClienteLiteral) as Map<String, dynamic>);
  }

  @override
  Future<MedidasClienteDto> obtenerMedidas(String token) async =>
      MedidasClienteDto.fromJson(jsonDecode(perfilConMedidasLiteral) as Map<String, dynamic>);

  @override
  Future<MedidasClienteDto> guardarMedidas(String token, MedidasClienteDto medidas) async {
    if (error != null) throw error!;
    guardadas = medidas;
    return medidas;
  }

  @override
  Future<void> borrarMedidas(String token) async => borradas = true;
}

void main() {
  group('DTO con payloads literales', () {
    test('recomendación con guía', () {
      final a = AsesorTallaDto.fromJson(jsonDecode(asesorClienteLiteral) as Map<String, dynamic>);
      expect(a.recomendacion!.codigo, '38');
      expect(a.recomendacion!.idTalla, 8);
      expect(a.recomendacion!.confianza, 'alta');
      expect(a.recomendacion!.motivos.single, startsWith('Según tus medidas'));
      expect(a.guia!.categoria, 'Vestidos');
      expect(a.guia!.filas[1].busto, [86, 91]);
      expect(FilaGuiaDto.textoRango(a.guia!.filas[1].busto), '86–91');
      expect(FilaGuiaDto.textoRango(null), '—');
    });

    test('visitante y sin datos', () {
      final v = AsesorTallaDto.fromJson(jsonDecode(asesorVisitanteLiteral) as Map<String, dynamic>);
      expect(v.recomendacion, isNull);
      expect(v.sinRecomendacion, 'SIN_SESION');
      expect(v.guia, isNotNull);
      final s = AsesorTallaDto.fromJson(jsonDecode(asesorSinDatosLiteral) as Map<String, dynamic>);
      expect((s.sinRecomendacion, s.guia), ('SIN_DATOS', null));
    });

    test('medidas: lectura del perfil y envío solo de lo escrito', () {
      final m = MedidasClienteDto.fromJson(jsonDecode(perfilConMedidasLiteral) as Map<String, dynamic>);
      expect((m.alturaCm, m.bustoCm, m.cinturaCm, m.caderaCm), (null, 90, 70, 96));
      expect(const MedidasClienteDto(alturaCm: 165).toJson(), {'altura_cm': 165});
    });
  });

  group('Datasource', () {
    test('recomendar con token', () async {
      late http.Request enviada;
      final ds = AsesorTallaRemotoDatasource(client: MockClient((p) async {
        enviada = p;
        return _r(asesorClienteLiteral, 200);
      }));
      final a = await ds.recomendar(1, token: 'tk');
      expect(enviada.url.path, '/api/v1/asesor-talla/productos/1');
      expect(enviada.headers['Authorization'], 'Bearer tk');
      expect(a.recomendacion!.codigo, '38');
    });

    test('guardar medidas hace PATCH al perfil con solo las escritas', () async {
      late http.Request enviada;
      final ds = AsesorTallaRemotoDatasource(client: MockClient((p) async {
        enviada = p;
        return _r(perfilConMedidasLiteral, 200);
      }));
      await ds.guardarMedidas('tk', const MedidasClienteDto(bustoCm: 90));
      expect((enviada.method, enviada.url.path), ('PATCH', '/api/v1/perfil'));
      expect(jsonDecode(enviada.body), {'busto_cm': 90});
    });

    test('borrar medidas: DELETE con 204 sin cuerpo', () async {
      late http.Request enviada;
      final ds = AsesorTallaRemotoDatasource(client: MockClient((p) async {
        enviada = p;
        return http.Response('', 204);
      }));
      await ds.borrarMedidas('tk');
      expect((enviada.method, enviada.url.path), ('DELETE', '/api/v1/perfil/medidas'));
    });

    test('traduce el 422 de Pydantic a un mensaje legible', () async {
      final ds = AsesorTallaRemotoDatasource(client: MockClient((_) async => _r(
          '{"detail": [{"msg": "Input should be less than or equal to 200"}]}', 422)));
      expect(
        () => ds.guardarMedidas('tk', const MedidasClienteDto(bustoCm: 300)),
        throwsA(isA<AsesorTallaExcepcion>().having((e) => e.mensaje, 'mensaje', contains('200'))),
      );
    });
  });

  group('BLoC', () {
    test('asesor: carga y si falla queda no disponible', () async {
      final repo = RepoFalso();
      final bloc = AsesorTallaBloc(repositorio: repo);
      await bloc.cargar(1, token: 'tk');
      expect(bloc.estado, isA<AsesorTallaCargado>());
      repo.error = const AsesorTallaExcepcion('x');
      await bloc.cargar(1);
      expect(bloc.estado, isA<AsesorTallaNoDisponible>());
    });

    test('medidas: valida rangos sin llamar al backend', () async {
      final repo = RepoFalso();
      final bloc = MedidasBloc(token: 'tk', repositorio: repo);
      await bloc.cargar();
      await bloc.guardar(const MedidasClienteDto(alturaCm: 300));
      expect((bloc.estado as MedidasListas).error, contains('120 y 220'));
      await bloc.guardar(const MedidasClienteDto());
      expect((bloc.estado as MedidasListas).error, 'Escribe al menos una medida.');
      expect(repo.guardadas, isNull);
    });

    test('medidas: guardar y borrar', () async {
      final repo = RepoFalso();
      final bloc = MedidasBloc(token: 'tk', repositorio: repo);
      await bloc.cargar();
      expect((bloc.estado as MedidasListas).medidas.bustoCm, 90);
      await bloc.guardar(const MedidasClienteDto(bustoCm: 92));
      expect(repo.guardadas!.bustoCm, 92);
      expect((bloc.estado as MedidasListas).mensaje, contains('guardadas'));
      await bloc.borrar();
      expect(repo.borradas, isTrue);
      expect((bloc.estado as MedidasListas).medidas.vacias, isTrue);
    });
  });
}
