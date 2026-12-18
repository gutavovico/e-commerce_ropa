import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:ec_mobile/src/core/theme/app_theme.dart';

import '../../datos/modelos/asesor_talla_dto.dart';
import '../../dominio/asesor_talla_repositorio.dart';
import '../bloc/asesor_talla_bloc.dart';

/// CU-I02 · «Mis medidas» (AC-6). Hoja que se abre desde Perfil: opcionales, en cm, y borrables.
class PantallaMisMedidas extends StatefulWidget {
  final String token;
  final AsesorTallaRepositorio? repositorio;

  const PantallaMisMedidas({super.key, required this.token, this.repositorio});

  @override
  State<PantallaMisMedidas> createState() => _PantallaMisMedidasState();
}

class _PantallaMisMedidasState extends State<PantallaMisMedidas> {
  late final MedidasBloc _bloc;
  final _altura = TextEditingController();
  final _busto = TextEditingController();
  final _cintura = TextEditingController();
  final _cadera = TextEditingController();
  bool _rellenado = false;

  @override
  void initState() {
    super.initState();
    _bloc = MedidasBloc(token: widget.token, repositorio: widget.repositorio)..addListener(_alCambiar);
    _bloc.cargar();
  }

  void _alCambiar() {
    final e = _bloc.estado;
    if (e is MedidasListas && !_rellenado) {
      _rellenar(e.medidas);
      _rellenado = true;
    }
    if (mounted) setState(() {});
  }

  void _rellenar(MedidasClienteDto m) {
    _altura.text = m.alturaCm?.toString() ?? '';
    _busto.text = m.bustoCm?.toString() ?? '';
    _cintura.text = m.cinturaCm?.toString() ?? '';
    _cadera.text = m.caderaCm?.toString() ?? '';
  }

  @override
  void dispose() {
    _bloc.removeListener(_alCambiar);
    _bloc.dispose();
    for (final c in [_altura, _busto, _cintura, _cadera]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _borrar() async {
    await _bloc.borrar();
    _rellenar(const MedidasClienteDto());
  }

  Widget _campo(String etiqueta, String rango, TextEditingController c, Key key) => TextField(
        key: key,
        controller: c,
        keyboardType: TextInputType.number,
        inputFormatters: [FilteringTextInputFormatter.digitsOnly],
        decoration: InputDecoration(labelText: '$etiqueta (cm)', helperText: rango),
      );

  @override
  Widget build(BuildContext context) {
    final e = _bloc.estado;
    return Scaffold(
      appBar: AppBar(leading: const BackButton(), title: const Text('Mis medidas')),
      body: e is MedidasCargando
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(AppSpacing.space4),
              children: [
                Text(
                  'Opcionales, en centímetros. Solo tú las ves; sirven para recomendarte tu talla en cada prenda.',
                  style: AppTypography.caption,
                ),
                const SizedBox(height: AppSpacing.space4),
                _campo('Altura', '120 a 220', _altura, const Key('medida-altura')),
                _campo('Busto', '50 a 200', _busto, const Key('medida-busto')),
                _campo('Cintura', '50 a 200', _cintura, const Key('medida-cintura')),
                _campo('Cadera', '50 a 200', _cadera, const Key('medida-cadera')),
                const SizedBox(height: AppSpacing.space4),
                if (e is MedidasListas && e.mensaje != null)
                  Text(e.mensaje!, style: AppTypography.caption.copyWith(color: AppColors.emerald700)),
                if (e is MedidasListas && e.error != null)
                  Text(e.error!, style: AppTypography.caption.copyWith(color: AppColors.rose700)),
                const SizedBox(height: AppSpacing.space3),
                FilledButton(
                  key: const Key('btn-guardar-medidas'),
                  onPressed: e is MedidasListas && e.guardando
                      ? null
                      : () => _bloc.guardar(MedidasClienteDto(
                            alturaCm: int.tryParse(_altura.text),
                            bustoCm: int.tryParse(_busto.text),
                            cinturaCm: int.tryParse(_cintura.text),
                            caderaCm: int.tryParse(_cadera.text),
                          )),
                  child: const Text('Guardar medidas'),
                ),
                if (e is MedidasListas && !e.medidas.vacias)
                  TextButton(
                    key: const Key('btn-borrar-medidas'),
                    onPressed: _borrar,
                    child: const Text('Borrar mis medidas'),
                  ),
              ],
            ),
    );
  }
}
