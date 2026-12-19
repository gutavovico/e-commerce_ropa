// CU-I05 · T-12 y T-13: DTO, API, bloc compartido, corazón y pantalla «Mi lista de deseos».
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:ec_mobile/src/modulos/catalogo/cu07_detalle_producto/presentacion/pantallas/pantalla_producto_detalle.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i05_lista_deseos/datos/lista_deseos_api.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i05_lista_deseos/datos/lista_deseos_dto.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i05_lista_deseos/presentacion/boton_deseo.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i05_lista_deseos/presentacion/lista_deseos_bloc.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i05_lista_deseos/presentacion/pantalla_lista_deseos.dart';

import 'mocks/mock_lista_deseos.dart';

ListaDeseosDto _lista() => ListaDeseosDto.fromJson(jsonDecode(listaLiteral) as Map<String, dynamic>);

void main() {
  group('DTO', () {
    test('parsea el payload literal; importes como cadena', () {
      final d = DeseoDto.fromJson(jsonDecode(deseoLiteral) as Map<String, dynamic>);
      expect(d.idProducto, 1);
      expect(d.talla, '38');
      expect(d.precioActual, '756.50');
      expect(d.bajoDePrecio, isFalse);
      final l = _lista();
      expect(l.items[1].bajoDePrecio, isTrue);
      expect(l.items[1].talla, isNull);
    });
  });

  group('API', () {
    test('PUT con la talla, cabeceras y error con el detail del backend', () async {
      late http.Request enviada;
      final api = ListaDeseosApiImpl(client: MockClient((r) async {
        enviada = r;
        if (r.method == 'PUT') return http.Response.bytes(utf8.encode(deseoLiteral), 200);
        return http.Response.bytes(utf8.encode(jsonEncode({'detail': 'No estás registrada en esta tienda.'})), 403);
      }));
      final d = await api.guardar(1, idTalla: 8, token: 'jwt');
      expect(enviada.url.path, endsWith('/api/v1/lista-deseos/1'));
      expect(jsonDecode(enviada.body), {'id_talla': 8});
      expect(enviada.headers['Authorization'], 'Bearer jwt');
      expect(d.nombre, 'Vestido plisado en seda natural');
      expect(
        () => api.ids(token: 'jwt'),
        throwsA(isA<ListaDeseosException>().having((e) => e.mensaje, 'mensaje', contains('registrada'))),
      );
    });

    test('DELETE 204 sin cuerpo no falla', () async {
      final api = ListaDeseosApiImpl(client: MockClient((r) async => http.Response('', 204)));
      await api.quitar(1, token: 'jwt');
    });
  });

  group('ListaDeseosBloc', () {
    test('carga los ids una vez por sesión y alterna con la API', () async {
      final api = ListaDeseosApiFalsa(idsIniciales: [4]);
      final bloc = ListaDeseosBloc(api: api);
      await bloc.cargar('jwt');
      expect(bloc.contiene(4), isTrue);
      expect(await bloc.alternar(1, token: 'jwt', idTalla: 8), ResultadoDeseo.anadido);
      expect(bloc.total, 2);
      expect(await bloc.alternar(1, token: 'jwt'), ResultadoDeseo.quitado);
      expect(api.quitadas, [1]);
    });

    test('sin sesión no llama a la API; un rechazo deshace el corazón', () async {
      final api = ListaDeseosApiFalsa();
      final bloc = ListaDeseosBloc(api: api);
      expect(await bloc.alternar(1, token: null), ResultadoDeseo.sinSesion);
      api.fallo = const ListaDeseosException('No estás registrada en esta tienda.', codigoHttp: 403);
      await expectLater(bloc.alternar(1, token: 'jwt'), throwsA(isA<ListaDeseosException>()));
      expect(bloc.contiene(1), isFalse);
    });

    test('otra sesión vacía la lista cargada', () async {
      final bloc = ListaDeseosBloc(api: ListaDeseosApiFalsa(idsIniciales: [1]));
      await bloc.cargar('jwt-a');
      await bloc.cargar(null);
      expect(bloc.total, 0);
    });
  });

  group('Widgets', () {
    testWidgets('BotonDeseo: guarda con la talla y avisa; sin sesión pide iniciarla', (tester) async {
      final api = ListaDeseosApiFalsa();
      final bloc = ListaDeseosBloc(api: api);
      await tester.pumpWidget(MaterialApp(
        home: Scaffold(
          body: Column(children: [
            BotonDeseo(idProducto: 1, token: 'jwt', idTalla: () => 8, bloc: bloc),
            BotonDeseo(idProducto: 2, token: null, bloc: bloc),
          ]),
        ),
      ));
      await tester.tap(find.byKey(const ValueKey('deseo-1')));
      await tester.pump();
      expect(api.guardadas, [1]);
      expect(find.byIcon(Icons.favorite), findsOneWidget);
      expect(find.textContaining('te avisaremos'), findsOneWidget);

      await tester.tap(find.byKey(const ValueKey('deseo-2')));
      await tester.pump();
      expect(find.textContaining('Inicia sesión'), findsOneWidget);
      expect(api.guardadas, [1]);
    });

    testWidgets('PantallaListaDeseos: precio, bajada, stock, avisos y quitar', (tester) async {
      final api = ListaDeseosApiFalsa(listaInicial: _lista());
      final bloc = ListaDeseosBloc(api: api);
      await tester.pumpWidget(MaterialApp(home: PantallaListaDeseos(token: 'jwt', bloc: bloc)));
      await tester.pumpAndSettle();

      expect(find.byType(BackButton), findsOneWidget);
      expect(find.text('Talla 38'), findsOneWidget);
      expect(find.text('Hay stock de tu talla'), findsOneWidget);
      expect(find.text('Bajó de precio'), findsOneWidget);
      expect(find.text('Agotada: te avisaremos'), findsOneWidget);
      expect(bloc.ids, {1, 4});

      await tester.tap(find.byKey(const Key('alertas-1')));
      await tester.pumpAndSettle();
      expect(api.alertasCambiadas, [(1, false)]);

      await tester.tap(find.byKey(const Key('alertas-todas')));
      await tester.pumpAndSettle();
      expect(api.alertasTodasValor, isNotNull);

      await tester.tap(find.byKey(const Key('quitar-4')));
      await tester.pumpAndSettle();
      expect(api.quitadas, [4]);
      expect(find.byKey(const Key('deseo-4')), findsNothing);
      expect(bloc.contiene(4), isFalse);
    });

    testWidgets('PantallaListaDeseos: pulsar la prenda abre su detalle', (tester) async {
      final api = ListaDeseosApiFalsa(listaInicial: _lista());
      final rutas = <Route<dynamic>>[];
      await tester.pumpWidget(MaterialApp(
        navigatorObservers: [_Observador(rutas)],
        home: PantallaListaDeseos(token: 'jwt', bloc: ListaDeseosBloc(api: api)),
      ));
      await tester.pumpAndSettle();
      rutas.clear();

      await tester.tap(find.byKey(const Key('abrir-deseo-1')));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 400));
      expect(rutas, hasLength(1));
      expect(find.byType(PantallaProductoDetalle), findsOneWidget);
    });

    testWidgets('PantallaListaDeseos: estado vacío sin números inventados', (tester) async {
      final api = ListaDeseosApiFalsa(listaInicial: const ListaDeseosDto(alertasActivas: true, items: []));
      await tester.pumpWidget(MaterialApp(home: PantallaListaDeseos(token: 'jwt', bloc: ListaDeseosBloc(api: api))));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('lista-deseos-vacia')), findsOneWidget);
      expect(find.byKey(const Key('alertas-todas')), findsNothing);
    });
  });
}

class _Observador extends NavigatorObserver {
  _Observador(this.rutas);
  final List<Route<dynamic>> rutas;
  @override
  void didPush(Route<dynamic> route, Route<dynamic>? previousRoute) => rutas.add(route);
}
