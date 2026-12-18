import 'package:flutter/foundation.dart';

import '../../datos/fuentes_datos/asesor_talla_remoto_datasource.dart';
import '../../datos/modelos/asesor_talla_dto.dart';
import '../../dominio/asesor_talla_repositorio.dart';

sealed class AsesorTallaEstado {
  const AsesorTallaEstado();
}

class AsesorTallaCargando extends AsesorTallaEstado {
  const AsesorTallaCargando();
}

class AsesorTallaCargado extends AsesorTallaEstado {
  final AsesorTallaDto asesor;
  const AsesorTallaCargado(this.asesor);
}

/// Si el asesor falla, el detalle sigue igual: la tarjeta no se muestra.
class AsesorTallaNoDisponible extends AsesorTallaEstado {
  const AsesorTallaNoDisponible();
}

/// CU-I02 · Recomendación de talla para una prenda.
class AsesorTallaBloc extends ChangeNotifier {
  final AsesorTallaRepositorio _repositorio;

  AsesorTallaBloc({AsesorTallaRepositorio? repositorio})
      : _repositorio = repositorio ?? AsesorTallaRemotoDatasource();

  AsesorTallaEstado _estado = const AsesorTallaCargando();
  AsesorTallaEstado get estado => _estado;
  bool _cerrado = false;

  Future<void> cargar(int idProducto, {String? token}) async {
    _emitir(const AsesorTallaCargando());
    try {
      _emitir(AsesorTallaCargado(await _repositorio.recomendar(idProducto, token: token)));
    } catch (_) {
      _emitir(const AsesorTallaNoDisponible());
    }
  }

  void _emitir(AsesorTallaEstado e) {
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

sealed class MedidasEstado {
  const MedidasEstado();
}

class MedidasCargando extends MedidasEstado {
  const MedidasCargando();
}

class MedidasListas extends MedidasEstado {
  final MedidasClienteDto medidas;
  final String? mensaje;
  final String? error;
  final bool guardando;
  const MedidasListas(this.medidas, {this.mensaje, this.error, this.guardando = false});
}

/// CU-I02 · «Mis medidas» del cliente (AC-6).
class MedidasBloc extends ChangeNotifier {
  final AsesorTallaRepositorio _repositorio;
  final String token;

  MedidasBloc({required this.token, AsesorTallaRepositorio? repositorio})
      : _repositorio = repositorio ?? AsesorTallaRemotoDatasource();

  MedidasEstado _estado = const MedidasCargando();
  MedidasEstado get estado => _estado;
  MedidasClienteDto _actuales = const MedidasClienteDto();
  bool _cerrado = false;

  Future<void> cargar() async {
    _emitir(const MedidasCargando());
    try {
      _actuales = await _repositorio.obtenerMedidas(token);
      _emitir(MedidasListas(_actuales));
    } on AsesorTallaExcepcion catch (e) {
      _emitir(MedidasListas(_actuales, error: e.mensaje));
    }
  }

  /// Valida 120–220 (altura) y 50–200 (contornos) antes de enviar.
  Future<void> guardar(MedidasClienteDto medidas) async {
    final error = validar(medidas);
    if (error != null) {
      _emitir(MedidasListas(_actuales, error: error));
      return;
    }
    _emitir(MedidasListas(_actuales, guardando: true));
    try {
      _actuales = await _repositorio.guardarMedidas(token, medidas);
      _emitir(MedidasListas(_actuales, mensaje: 'Medidas guardadas. Las usaremos para recomendarte tu talla.'));
    } on AsesorTallaExcepcion catch (e) {
      _emitir(MedidasListas(_actuales, error: e.mensaje));
    }
  }

  Future<void> borrar() async {
    try {
      await _repositorio.borrarMedidas(token);
      _actuales = const MedidasClienteDto();
      _emitir(MedidasListas(_actuales, mensaje: 'Medidas borradas.'));
    } on AsesorTallaExcepcion catch (e) {
      _emitir(MedidasListas(_actuales, error: e.mensaje));
    }
  }

  static String? validar(MedidasClienteDto m) {
    if (m.vacias) return 'Escribe al menos una medida.';
    bool fuera(int? v, int min, int max) => v != null && (v < min || v > max);
    if (fuera(m.alturaCm, 120, 220)) return 'La altura debe estar entre 120 y 220 cm.';
    if (fuera(m.bustoCm, 50, 200) || fuera(m.cinturaCm, 50, 200) || fuera(m.caderaCm, 50, 200)) {
      return 'Busto, cintura y cadera deben estar entre 50 y 200 cm.';
    }
    return null;
  }

  void _emitir(MedidasEstado e) {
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
