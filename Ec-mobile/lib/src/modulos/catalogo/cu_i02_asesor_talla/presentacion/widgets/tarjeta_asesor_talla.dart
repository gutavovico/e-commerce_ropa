import 'package:flutter/material.dart';

import 'package:ec_mobile/src/core/theme/app_theme.dart';

import '../../datos/modelos/asesor_talla_dto.dart';
import '../../dominio/asesor_talla_repositorio.dart';
import '../bloc/asesor_talla_bloc.dart';

/// CU-I02 · Tarjeta del asesor de talla bajo el selector de tallas del detalle.
/// Pulsar la talla la selecciona (AC-5); nunca añade nada a la bolsa.
class TarjetaAsesorTalla extends StatefulWidget {
  final int idProducto;
  final String? token;
  final AsesorTallaRepositorio? repositorio;
  final ValueChanged<int> alElegirTalla;

  const TarjetaAsesorTalla({
    super.key,
    required this.idProducto,
    required this.alElegirTalla,
    this.token,
    this.repositorio,
  });

  @override
  State<TarjetaAsesorTalla> createState() => _TarjetaAsesorTallaState();
}

class _TarjetaAsesorTallaState extends State<TarjetaAsesorTalla> {
  late final AsesorTallaBloc _bloc;

  @override
  void initState() {
    super.initState();
    _bloc = AsesorTallaBloc(repositorio: widget.repositorio)..addListener(_alCambiar);
    _bloc.cargar(widget.idProducto, token: widget.token);
  }

  void _alCambiar() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _bloc.removeListener(_alCambiar);
    _bloc.dispose();
    super.dispose();
  }

  void _abrirGuia(GuiaTallasDto guia, int? idRecomendada) {
    showModalBottomSheet<void>(
      context: context,
      builder: (_) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.space4),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Guía de tallas · ${guia.categoria}', style: AppTypography.h3),
              const SizedBox(height: AppSpacing.space1),
              Text('Medidas del cuerpo en centímetros.', style: AppTypography.caption),
              const SizedBox(height: AppSpacing.space3),
              Table(
                key: const Key('tabla-guia-tallas'),
                children: [
                  TableRow(children: [
                    for (final t in const ['Talla', 'Busto', 'Cintura', 'Cadera'])
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: AppSpacing.space2),
                        child: Text(t, style: AppTypography.labelSmall),
                      ),
                  ]),
                  for (final f in guia.filas)
                    TableRow(children: [
                      for (final texto in [
                        f.codigo,
                        FilaGuiaDto.textoRango(f.busto),
                        FilaGuiaDto.textoRango(f.cintura),
                        FilaGuiaDto.textoRango(f.cadera),
                      ])
                        Padding(
                          padding: const EdgeInsets.symmetric(vertical: AppSpacing.space2),
                          child: Text(
                            texto,
                            style: f.idTalla == idRecomendada ? AppTypography.bodyMedium : AppTypography.body,
                          ),
                        ),
                    ]),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final estado = _bloc.estado;
    if (estado is! AsesorTallaCargado) return const SizedBox.shrink();
    final a = estado.asesor;
    final r = a.recomendacion;

    final contenido = <Widget>[
      if (r != null) ...[
        Wrap(
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: AppSpacing.space2,
          runSpacing: AppSpacing.space2,
          children: [
            Text('TU TALLA RECOMENDADA', style: AppTypography.labelSmall),
            FilledButton(
              key: const Key('btn-talla-recomendada'),
              onPressed: () => widget.alElegirTalla(r.idTalla),
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.black,
                visualDensity: VisualDensity.compact,
              ),
              child: Text(r.codigo),
            ),
            Text(textoConfianza[r.confianza] ?? r.confianza, style: AppTypography.caption),
          ],
        ),
        for (final m in r.motivos)
          Padding(
            padding: const EdgeInsets.only(top: AppSpacing.space1),
            child: Text(m, style: AppTypography.caption),
          ),
      ] else if (a.sinRecomendacion == 'SIN_DATOS')
        Text('¿No sabes tu talla? Completa tus medidas en Perfil y te recomendaremos una.',
            key: const Key('asesor-sin-datos'), style: AppTypography.caption)
      else if (a.sinRecomendacion == 'SIN_SESION')
        Text('Inicia sesión para ver tu talla recomendada.', style: AppTypography.caption),
      if (a.calce != null && r == null)
        Padding(
          padding: const EdgeInsets.only(top: AppSpacing.space1),
          child: Text('${textoCalce[a.calce]}, según los cambios de otros clientes.',
              style: AppTypography.caption.copyWith(color: AppColors.amber700)),
        ),
      if (a.guia != null)
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            key: const Key('btn-guia-tallas'),
            onPressed: () => _abrirGuia(a.guia!, r?.idTalla),
            icon: const Icon(Icons.straighten, size: 16),
            label: const Text('Guía de tallas'),
          ),
        ),
    ];
    if (contenido.isEmpty) return const SizedBox.shrink();

    return Container(
      key: const Key('tarjeta-asesor-talla'),
      width: double.infinity,
      margin: const EdgeInsets.only(top: AppSpacing.space3),
      padding: const EdgeInsets.all(AppSpacing.space3),
      decoration: BoxDecoration(
        color: AppColors.slate50,
        border: Border.all(color: AppColors.slate200),
        borderRadius: AppRadius.radiusSmall,
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: contenido),
    );
  }
}
