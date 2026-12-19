import 'package:flutter/foundation.dart';

import 'package:ec_mobile/src/core/empresa_actual.dart';

import '../datos/lista_deseos_api.dart';

/// Resultado de pulsar el corazón.
enum ResultadoDeseo { anadido, quitado, sinSesion }

/// CU-I05 · Ids de la lista de deseos del cliente en la tienda elegida. Compartido por Inicio, Catálogo, Buscar y el
/// detalle (antes cada uno tenía su propio conjunto en memoria y se perdía al cerrar la pantalla).
class ListaDeseosBloc extends ChangeNotifier {
  ListaDeseosBloc({ListaDeseosApi? api}) : _api = api ?? ListaDeseosApiImpl();

  /// Instancia compartida; las pruebas pueden sustituirla.
  static ListaDeseosBloc instancia = ListaDeseosBloc();

  final ListaDeseosApi _api;
  ListaDeseosApi get api => _api;

  Set<int> _ids = {};
  String? _cargadoPara;

  Set<int> get ids => Set.unmodifiable(_ids);
  int get total => _ids.length;
  bool contiene(int idProducto) => _ids.contains(idProducto);

  String? _clave(String? token) {
    if (token == null || token.isEmpty) return null;
    return '$token@${EmpresaActual.instancia.empresa?.codigo ?? ''}';
  }

  /// Carga los ids una vez por sesión y tienda; otra sesión o tienda vacía lo anterior.
  Future<void> cargar(String? token) async {
    final clave = _clave(token);
    if (clave == _cargadoPara) return;
    _ids = {};
    _cargadoPara = clave;
    notifyListeners();
    if (clave == null) return;
    try {
      final ids = await _api.ids(token: token!);
      if (_cargadoPara == clave) {
        _ids = ids.toSet();
        notifyListeners();
      }
    } catch (_) {
      if (_cargadoPara == clave) _cargadoPara = null; // se reintentará
    }
  }

  /// Añade o quita, pintándolo al momento; si el servidor lo rechaza, lo deshace y relanza el error.
  Future<ResultadoDeseo> alternar(int idProducto, {required String? token, int? idTalla}) async {
    if (token == null || token.isEmpty) return ResultadoDeseo.sinSesion;
    final estaba = _ids.contains(idProducto);
    _fijar(idProducto, !estaba);
    try {
      if (estaba) {
        await _api.quitar(idProducto, token: token);
      } else {
        await _api.guardar(idProducto, idTalla: idTalla, token: token);
      }
      return estaba ? ResultadoDeseo.quitado : ResultadoDeseo.anadido;
    } catch (_) {
      _fijar(idProducto, estaba);
      rethrow;
    }
  }

  /// La pantalla de la lista reemplaza los ids con lo que devuelve el servidor.
  void reemplazar(Iterable<int> ids) {
    _ids = ids.toSet();
    notifyListeners();
  }

  void quitado(int idProducto) => _fijar(idProducto, false);

  void _fijar(int idProducto, bool presente) {
    final nuevo = Set<int>.from(_ids);
    presente ? nuevo.add(idProducto) : nuevo.remove(idProducto);
    _ids = nuevo;
    notifyListeners();
  }
}
