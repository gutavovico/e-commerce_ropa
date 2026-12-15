// CU-I01 · T-19: pantalla de resultados de la búsqueda por foto y botón en Buscar.
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:ec_mobile/src/modulos/catalogo/cu06_buscar_filtrar/presentacion/pantallas/pantalla_buscar_productos.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/datos/modelos/busqueda_visual_dto.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/dominio/busqueda_visual_repositorio.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/presentacion/bloc/busqueda_visual_bloc.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i01_busqueda_visual/presentacion/pantallas/pantalla_busqueda_visual.dart';

import 'mocks/mock_busqueda_visual.dart';

// PNG 1×1 válido para Image.memory.
final Uint8List _png = base64Decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==',
);

class _Repo implements BusquedaVisualRepositorio {
  final bool disponible;
  final BusquedaVisualRespuestaDto? respuesta;
  final BusquedaVisualExcepcion? error;

  _Repo({this.disponible = true, this.respuesta, this.error});

  @override
  Future<EstadoBusquedaVisualDto> estado({String? token}) async =>
      EstadoBusquedaVisualDto(disponible: disponible, motivo: disponible ? null : 'PLAN');

  @override
  Future<BusquedaVisualRespuestaDto> buscar(Uint8List foto, String nombreArchivo, {String? token}) async {
    if (error != null) throw error!;
    return respuesta!;
  }
}

BusquedaVisualRespuestaDto _literal({bool vacia = false}) {
  final json = jsonDecode(respuestaBusquedaVisualLiteral) as Map<String, dynamic>;
  if (vacia) json['resultados'] = <dynamic>[];
  return BusquedaVisualRespuestaDto.fromJson(json);
}

Widget _pantalla(_Repo repo) => MaterialApp(
      home: PantallaBusquedaVisual(
        foto: _png,
        nombreArchivo: 'foto.png',
        bloc: BusquedaVisualBloc(repositorio: repo),
        habilitarImagenesRed: false,
      ),
    );

void main() {
  testWidgets('AC-1/AC-2: muestra lo reconocido y las prendas con importe, parecido y stock', (tester) async {
    await tester.pumpWidget(_pantalla(_Repo(respuesta: _literal())));
    await tester.pumpAndSettle();

    expect(find.byType(BackButton), findsOneWidget); // hoja: con retroceso, sin barra de navegación
    expect(find.byType(BottomNavigationBar), findsNothing);
    expect(find.text('algodón'), findsOneWidget);
    expect(find.text('Top lencero en lino y seda Milano'), findsOneWidget);
    expect(find.text('100% parecido'), findsOneWidget);
    expect(find.text('18 en tiendas'), findsNWidgets(2));
    expect(find.textContaining('240,00'), findsOneWidget);
    expect(find.textContaining('€'), findsNothing);
  });

  testWidgets('AC-4: sin parecidos ofrece buscar por texto y devuelve el texto al cerrar', (tester) async {
    String? devuelto;
    await tester.pumpWidget(MaterialApp(
      home: Builder(
        builder: (context) => TextButton(
          onPressed: () async {
            devuelto = await Navigator.push<String>(
              context,
              MaterialPageRoute(
                builder: (_) => PantallaBusquedaVisual(
                  foto: _png,
                  nombreArchivo: 'f.png',
                  bloc: BusquedaVisualBloc(repositorio: _Repo(respuesta: _literal(vacia: true))),
                  habilitarImagenesRed: false,
                ),
              ),
            );
          },
          child: const Text('abrir'),
        ),
      ),
    ));
    await tester.tap(find.text('abrir'));
    await tester.pumpAndSettle();

    expect(find.text('No encontramos prendas parecidas en esta tienda.'), findsOneWidget);
    await tester.tap(find.byKey(const Key('btn-buscar-texto-sugerido')));
    await tester.pumpAndSettle();
    expect(devuelto, 'camiseta negro');
  });

  testWidgets('AC-3: muestra el error del backend y permite elegir otra foto', (tester) async {
    const error = BusquedaVisualExcepcion('No reconocimos una prenda en la foto.', codigo: 'PRENDA_NO_RECONOCIDA');
    await tester.pumpWidget(_pantalla(_Repo(error: error)));
    await tester.pumpAndSettle();
    expect(find.text('No reconocimos una prenda en la foto.'), findsOneWidget);
    expect(find.text('Elegir otra foto'), findsOneWidget);
  });

  group('Botón en Buscar (AC-7)', () {
    testWidgets('aparece si la tienda tiene la búsqueda por foto', (tester) async {
      await tester.pumpWidget(MaterialApp(
        home: PantallaBuscarProductos(
          mostrarBottomNav: false,
          habilitarImagenesRed: false,
          busquedaVisual: _Repo(),
        ),
      ));
      await tester.pump();
      expect(find.byKey(const Key('btn-busqueda-visual')), findsOneWidget);
    });

    testWidgets('no aparece si el plan no la incluye', (tester) async {
      await tester.pumpWidget(MaterialApp(
        home: PantallaBuscarProductos(
          mostrarBottomNav: false,
          habilitarImagenesRed: false,
          busquedaVisual: _Repo(disponible: false),
        ),
      ));
      await tester.pump();
      expect(find.byKey(const Key('btn-busqueda-visual')), findsNothing);
    });
  });
}
