// CU-I03 · T-14 y T-15: DTO, BLoC y widgets de «Completa el look».
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:ec_mobile/src/modulos/catalogo/cu_i03_outfits/datos/outfits_api.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i03_outfits/datos/outfits_dto.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i03_outfits/presentacion/outfits_bloc.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i03_outfits/presentacion/seccion_completa_el_look.dart';
import 'package:ec_mobile/src/modulos/compras_pagos/cu11_gestionar_carrito/datos/datasources/carrito_api.dart';
import 'package:ec_mobile/src/modulos/compras_pagos/cu11_gestionar_carrito/datos/modelos/carrito_dto.dart';

import 'mocks/mock_outfits.dart';

List<LookDto> _looks() => LookDto.listaDesdeJson(jsonDecode(looksBlusaLiteral) as Map<String, dynamic>);

class _ApiFalsa implements OutfitsApi {
  final List<LookDto> looks;
  _ApiFalsa(this.looks);
  @override
  Future<List<LookDto>> looksDe(int idProducto, {String? token}) async => looks;
}

/// Bolsa falsa: la segunda prenda falla por stock, como respondería el backend.
class _BolsaFalsa implements CarritoApi {
  final List<int> enviadas = [];
  @override
  Future<CarritoDto> agregarItem(ItemAgregarInDto datos, {required String token}) async {
    enviadas.add(datos.idVariante);
    if (enviadas.length == 2) {
      throw const CarritoException('Sin stock en esa talla.', codigoHttp: 409, codigo: 'STOCK_INSUFICIENTE');
    }
    return CarritoDto.fromJson(const {'items': []});
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Widget _app(OutfitsBloc bloc, {List<int>? abiertas}) => MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: SeccionCompletaElLook(
            idProducto: 3,
            bloc: bloc,
            habilitarImagenesRed: false,
            alAbrirPrenda: (id) => abiertas?.add(id),
          ),
        ),
      ),
    );

void main() {
  group('DTO con el payload literal', () {
    test('looks, curado primero, totales como cadena y talla recomendada', () {
      final looks = _looks();
      expect(looks, hasLength(2));
      expect(looks[0].curado, isTrue);
      expect(looks[0].nombre, 'Oficina elegante');
      expect(looks[0].total, '1470.00');
      expect(looks[1].motivos.first, 'Otros clientes las compraron juntas');
      final falda = looks[1].prendas[1];
      expect(falda.idTallaRecomendada, 3);
      expect(falda.variantePorDefecto!.talla, 'M');  // O7: la del asesor
      expect(looks[0].prendas[0].variantePorDefecto!.idVariante, 8);  // sin recomendación: la primera disponible
    });

    test('el datasource envía el token y lee la lista', () async {
      late http.Request enviada;
      final api = OutfitsApiImpl(client: MockClient((p) async {
        enviada = p;
        return http.Response.bytes(utf8.encode(looksBlusaLiteral), 200);
      }));
      final looks = await api.looksDe(3, token: 'tk');
      expect(enviada.url.path, '/api/v1/outfits/productos/3');
      expect(enviada.headers['Authorization'], 'Bearer tk');
      expect(looks.first.prendas, hasLength(3));
    });
  });

  group('BLoC', () {
    test('O7: añade prenda por prenda y sigue aunque una falle', () async {
      final bolsa = _BolsaFalsa();
      final bloc = OutfitsBloc(api: _ApiFalsa(_looks()), bolsa: bolsa, token: 'tk');
      final r = await bloc.anadirLook([
        (idProducto: 3, nombre: 'Blusa', idVariante: 7),
        (idProducto: 4, nombre: 'Pantalón', idVariante: 10),
        (idProducto: 2, nombre: 'Blazer', idVariante: 5),
      ]);
      expect(bolsa.enviadas, [7, 10, 5]);
      expect(r.map((x) => x.ok), [true, false, true]);
      expect(r[1].mensaje, 'Sin stock en esa talla.');
    });

    test('AC-4: si el backend falla, lista vacía', () async {
      final bloc = OutfitsBloc(api: _ApiQueFalla(), token: 'tk');
      await bloc.cargar(3);
      expect((bloc.estado as OutfitsListos).looks, isEmpty);
    });
  });

  group('Widgets', () {
    testWidgets('AC-1/AC-2: muestra los looks, el de la tienda primero, con total y motivos', (tester) async {
      await tester.pumpWidget(_app(OutfitsBloc(api: _ApiFalsa(_looks()), token: 'tk')));
      await tester.pumpAndSettle();
      expect(find.text('PROPUESTO POR LA TIENDA · Oficina elegante'), findsOneWidget);
      expect(find.textContaining('Total del look'), findsNWidgets(2));
      expect(find.textContaining('1.470,00'), findsOneWidget);
      expect(find.text('· Otros clientes las compraron juntas'), findsOneWidget);
      expect(find.textContaining('€'), findsNothing);
    });

    testWidgets('AC-4: sin looks no se muestra la sección', (tester) async {
      await tester.pumpWidget(_app(OutfitsBloc(api: _ApiFalsa(const []), token: 'tk')));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('seccion-completa-el-look')), findsNothing);
    });

    testWidgets('AC-6: el visitante debe iniciar sesión', (tester) async {
      await tester.pumpWidget(_app(OutfitsBloc(api: _ApiFalsa(_looks()))));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('btn-anadir-look-0')), findsNothing);
      expect(find.text('Inicia sesión para añadir el look a la bolsa.'), findsNWidgets(2));
    });

    testWidgets('AC-7: pulsar otra prenda la abre', (tester) async {
      final abiertas = <int>[];
      await tester.pumpWidget(_app(OutfitsBloc(api: _ApiFalsa(_looks()), token: 'tk'), abiertas: abiertas));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('prenda-look-4')).first);
      expect(abiertas, [4]);
    });

    testWidgets('AC-5: la hoja preselecciona la talla del asesor y muestra el resultado', (tester) async {
      final bolsa = _BolsaFalsa();
      await tester.pumpWidget(_app(OutfitsBloc(api: _ApiFalsa(_looks()), bolsa: bolsa, token: 'tk')));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.byKey(const Key('btn-anadir-look-1')));
      await tester.tap(find.byKey(const Key('btn-anadir-look-1')));
      await tester.pumpAndSettle();

      expect(find.text('M · Camel (tu talla)'), findsOneWidget);
      await tester.tap(find.byKey(const Key('btn-confirmar-look')));
      await tester.pumpAndSettle();
      expect(bolsa.enviadas, [8, 132, 5]);
      expect(find.text('2 de 3 prendas añadidas a la bolsa.'), findsOneWidget);
      expect(find.textContaining('Sin stock en esa talla.'), findsOneWidget);
    });
  });
}

class _ApiQueFalla implements OutfitsApi {
  @override
  Future<List<LookDto>> looksDe(int idProducto, {String? token}) async => throw Exception('500');
}
