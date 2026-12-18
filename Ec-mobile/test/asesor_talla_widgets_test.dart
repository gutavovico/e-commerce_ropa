// CU-I02 · T-17 y T-18: tarjeta del asesor en el detalle y pantalla «Mis medidas».
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/datos/modelos/asesor_talla_dto.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/dominio/asesor_talla_repositorio.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/presentacion/pantallas/pantalla_mis_medidas.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i02_asesor_talla/presentacion/widgets/tarjeta_asesor_talla.dart';

import 'mocks/mock_asesor_talla.dart';

class _Repo implements AsesorTallaRepositorio {
  final String asesor;
  MedidasClienteDto? guardadas;
  bool borradas = false;

  _Repo([this.asesor = asesorClienteLiteral]);

  @override
  Future<AsesorTallaDto> recomendar(int idProducto, {String? token}) async =>
      AsesorTallaDto.fromJson(jsonDecode(asesor) as Map<String, dynamic>);

  @override
  Future<MedidasClienteDto> obtenerMedidas(String token) async =>
      MedidasClienteDto.fromJson(jsonDecode(perfilConMedidasLiteral) as Map<String, dynamic>);

  @override
  Future<MedidasClienteDto> guardarMedidas(String token, MedidasClienteDto medidas) async {
    guardadas = medidas;
    return medidas;
  }

  @override
  Future<void> borrarMedidas(String token) async => borradas = true;
}

Widget _tarjeta(_Repo repo, List<int> elegidas) => MaterialApp(
      home: Scaffold(
        body: TarjetaAsesorTalla(idProducto: 1, repositorio: repo, alElegirTalla: elegidas.add),
      ),
    );

void main() {
  testWidgets('AC-1/AC-5: muestra la talla recomendada y al pulsarla la elige', (tester) async {
    final elegidas = <int>[];
    await tester.pumpWidget(_tarjeta(_Repo(), elegidas));
    await tester.pumpAndSettle();

    expect(find.text('38'), findsOneWidget);
    expect(find.text('confianza alta'), findsOneWidget);
    expect(find.textContaining('Según tus medidas'), findsOneWidget);
    await tester.tap(find.byKey(const Key('btn-talla-recomendada')));
    expect(elegidas, [8]);
  });

  testWidgets('AC-7: abre la guía de tallas de la categoría', (tester) async {
    await tester.pumpWidget(_tarjeta(_Repo(), []));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('btn-guia-tallas')));
    await tester.pumpAndSettle();
    expect(find.text('Guía de tallas · Vestidos'), findsOneWidget);
    expect(find.text('86–91'), findsNWidgets(2)); // busto de la 38 y cadera de la 36
    expect(find.byKey(const Key('tabla-guia-tallas')), findsOneWidget);
  });

  testWidgets('AC-3: sin datos invita a completar las medidas', (tester) async {
    await tester.pumpWidget(_tarjeta(_Repo(asesorSinDatosLiteral), []));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('asesor-sin-datos')), findsOneWidget);
    expect(find.byKey(const Key('btn-guia-tallas')), findsNothing);
  });

  testWidgets('AC-8: talla única no muestra la tarjeta', (tester) async {
    await tester.pumpWidget(_tarjeta(
      _Repo('{"recomendacion": null, "sin_recomendacion": "TALLA_UNICA", "guia": null, "calce": null}'), []));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('tarjeta-asesor-talla')), findsNothing);
  });

  testWidgets('AC-6: «Mis medidas» carga, guarda y borra', (tester) async {
    final repo = _Repo();
    await tester.pumpWidget(MaterialApp(home: PantallaMisMedidas(token: 'tk', repositorio: repo)));
    await tester.pumpAndSettle();

    expect(find.byType(BackButton), findsOneWidget);
    expect(find.widgetWithText(TextField, '90'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('medida-altura')), '165');
    await tester.tap(find.byKey(const Key('btn-guardar-medidas')));
    await tester.pumpAndSettle();
    expect(repo.guardadas!.alturaCm, 165);
    expect(repo.guardadas!.bustoCm, 90);
    expect(find.textContaining('Medidas guardadas'), findsOneWidget);

    await tester.tap(find.byKey(const Key('btn-borrar-medidas')));
    await tester.pumpAndSettle();
    expect(repo.borradas, isTrue);
    expect(find.text('Medidas borradas.'), findsOneWidget);
  });

  testWidgets('AC-6: valores fuera de rango no se envían', (tester) async {
    final repo = _Repo();
    await tester.pumpWidget(MaterialApp(home: PantallaMisMedidas(token: 'tk', repositorio: repo)));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('medida-altura')), '300');
    await tester.tap(find.byKey(const Key('btn-guardar-medidas')));
    await tester.pumpAndSettle();
    expect(repo.guardadas, isNull);
    expect(find.textContaining('120 y 220'), findsOneWidget);
  });
}
