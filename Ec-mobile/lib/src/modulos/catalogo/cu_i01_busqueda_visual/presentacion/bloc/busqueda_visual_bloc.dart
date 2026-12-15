import 'package:flutter/foundation.dart';

import '../../datos/fuentes_datos/busqueda_visual_remoto_datasource.dart';
import '../../datos/modelos/busqueda_visual_dto.dart';
import '../../dominio/busqueda_visual_repositorio.dart';

const int maxBytesFotoVisual = 5 * 1024 * 1024;

sealed class BusquedaVisualEstado {
  const BusquedaVisualEstado();
}

class BusquedaVisualInicial extends BusquedaVisualEstado {
  const BusquedaVisualInicial();
}

class BusquedaVisualBuscando extends BusquedaVisualEstado {
  const BusquedaVisualBuscando();
}

/// AC-1/AC-2 (con resultados) y AC-4 (lista vacía con los atributos reconocidos).
class BusquedaVisualResultados extends BusquedaVisualEstado {
  final BusquedaVisualRespuestaDto respuesta;
  const BusquedaVisualResultados(this.respuesta);
}

class BusquedaVisualError extends BusquedaVisualEstado {
  final String mensaje;
  final String? codigo;
  const BusquedaVisualError(this.mensaje, {this.codigo});
}

/// CU-I01 · Estado de la búsqueda por foto en el móvil. La foto solo vive en memoria.
class BusquedaVisualBloc extends ChangeNotifier {
  final BusquedaVisualRepositorio _repositorio;
  final String? token;

  BusquedaVisualBloc({BusquedaVisualRepositorio? repositorio, this.token})
      : _repositorio = repositorio ?? BusquedaVisualRemotoDatasource();

  BusquedaVisualEstado _estado = const BusquedaVisualInicial();
  BusquedaVisualEstado get estado => _estado;

  bool _cerrado = false;

  Future<void> buscar(Uint8List foto, String nombreArchivo) async {
    if (foto.length > maxBytesFotoVisual) {  // AC-5 en el cliente; el servidor vuelve a validar
      _emitir(const BusquedaVisualError('La foto debe pesar como máximo 5 MB.', codigo: 'IMAGEN_NO_VALIDA'));
      return;
    }
    _emitir(const BusquedaVisualBuscando());
    try {
      final respuesta = await _repositorio.buscar(foto, nombreArchivo, token: token);
      _emitir(BusquedaVisualResultados(respuesta));
    } on BusquedaVisualExcepcion catch (e) {
      _emitir(BusquedaVisualError(e.mensaje, codigo: e.codigo));
    } catch (_) {
      _emitir(const BusquedaVisualError('No pudimos completar la búsqueda por foto. Inténtalo de nuevo.'));
    }
  }

  void _emitir(BusquedaVisualEstado estado) {
    if (_cerrado) return;
    _estado = estado;
    notifyListeners();
  }

  @override
  void dispose() {
    _cerrado = true;
    super.dispose();
  }
}
