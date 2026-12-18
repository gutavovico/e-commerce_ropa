import 'package:flutter/foundation.dart';

import 'package:ec_mobile/src/modulos/compras_pagos/cu11_gestionar_carrito/datos/datasources/carrito_api.dart';
import 'package:ec_mobile/src/modulos/compras_pagos/cu11_gestionar_carrito/datos/modelos/carrito_dto.dart';

import '../datos/outfits_api.dart';
import '../datos/outfits_dto.dart';

sealed class OutfitsEstado {
  const OutfitsEstado();
}

class OutfitsCargando extends OutfitsEstado {
  const OutfitsCargando();
}

/// AC-4: una lista vacía (o un fallo) se traduce en no mostrar la sección.
class OutfitsListos extends OutfitsEstado {
  final List<LookDto> looks;
  const OutfitsListos(this.looks);
}

/// Resultado de añadir una prenda del look a la bolsa (O7).
class ResultadoPrendaBolsa {
  final int idProducto;
  final String nombre;
  final bool ok;
  final String? mensaje;
  const ResultadoPrendaBolsa({required this.idProducto, required this.nombre, required this.ok, this.mensaje});
}

/// CU-I03 · Looks de una prenda y «Añadir el look a la bolsa» con la bolsa existente (CU11).
class OutfitsBloc extends ChangeNotifier {
  final OutfitsApi _api;
  final CarritoApi _bolsa;
  final String? token;

  OutfitsBloc({OutfitsApi? api, CarritoApi? bolsa, this.token})
      : _api = api ?? OutfitsApiImpl(),
        _bolsa = bolsa ?? CarritoApiImpl();

  OutfitsEstado _estado = const OutfitsCargando();
  OutfitsEstado get estado => _estado;
  bool _cerrado = false;

  bool get haySesion => token != null && token!.isNotEmpty;

  Future<void> cargar(int idProducto) async {
    _emitir(const OutfitsCargando());
    try {
      _emitir(OutfitsListos(await _api.looksDe(idProducto, token: token)));
    } catch (_) {
      _emitir(const OutfitsListos([]));
    }
  }

  /// Añade cada prenda con la variante elegida, en orden; una que falla no detiene las demás.
  Future<List<ResultadoPrendaBolsa>> anadirLook(List<({int idProducto, String nombre, int idVariante})> prendas) async {
    final resultado = <ResultadoPrendaBolsa>[];
    for (final p in prendas) {
      try {
        await _bolsa.agregarItem(ItemAgregarInDto(idVariante: p.idVariante), token: token ?? '');
        resultado.add(ResultadoPrendaBolsa(idProducto: p.idProducto, nombre: p.nombre, ok: true));
      } on CarritoException catch (e) {
        resultado.add(ResultadoPrendaBolsa(idProducto: p.idProducto, nombre: p.nombre, ok: false, mensaje: e.mensaje));
      } catch (_) {
        resultado.add(ResultadoPrendaBolsa(
            idProducto: p.idProducto, nombre: p.nombre, ok: false, mensaje: 'No se pudo añadir a la bolsa.'));
      }
    }
    return resultado;
  }

  void _emitir(OutfitsEstado e) {
    if (_cerrado) return;
    _estado = e;
    notifyListeners();
  }

  @override
  void dispose() {
    _cerrado = true;
    super.dispose();
  }
}
