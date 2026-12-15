import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import 'package:ec_mobile/src/core/moneda.dart';
import 'package:ec_mobile/src/core/theme/app_theme.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu07_detalle_producto/presentacion/pantallas/pantalla_producto_detalle.dart';

import '../../datos/modelos/busqueda_visual_dto.dart';
import '../bloc/busqueda_visual_bloc.dart';

/// CU-I01 · Hoja con los resultados de la búsqueda por foto. Devuelve con `Navigator.pop` el texto a
/// buscar si no hubo parecidos y el cliente acepta la búsqueda por texto (AC-4).
class PantallaBusquedaVisual extends StatefulWidget {
  final Uint8List foto;
  final String nombreArchivo;
  final String? token;
  final BusquedaVisualBloc? bloc;
  final bool habilitarImagenesRed;

  const PantallaBusquedaVisual({
    super.key,
    required this.foto,
    required this.nombreArchivo,
    this.token,
    this.bloc,
    this.habilitarImagenesRed = true,
  });

  @override
  State<PantallaBusquedaVisual> createState() => _PantallaBusquedaVisualState();
}

class _PantallaBusquedaVisualState extends State<PantallaBusquedaVisual> {
  late final BusquedaVisualBloc _bloc;
  late final bool _blocPropio;

  @override
  void initState() {
    super.initState();
    _blocPropio = widget.bloc == null;
    _bloc = widget.bloc ?? BusquedaVisualBloc(token: widget.token);
    _bloc.addListener(_alCambiar);
    _bloc.buscar(widget.foto, widget.nombreArchivo);
  }

  void _alCambiar() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _bloc.removeListener(_alCambiar);
    if (_blocPropio) _bloc.dispose();
    super.dispose();
  }

  void _abrirDetalle(ResultadoVisualDto item) {
    Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => PantallaProductoDetalle(
          idProducto: item.idProducto,
          token: widget.token,
          habilitarImagenesRed: widget.habilitarImagenesRed,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.white,
      appBar: AppBar(
        leading: const BackButton(),
        title: Text('Buscar por foto', style: AppTypography.h3),
        backgroundColor: AppColors.white,
        foregroundColor: AppColors.primaryDark,
        elevation: 0,
      ),
      body: ListView(
        padding: const EdgeInsets.all(AppSpacing.space4),
        children: [
          Center(
            child: ClipRRect(
              borderRadius: AppRadius.radiusMedium,
              child: Image.memory(
                widget.foto,
                height: AppSpacing.space7 * 2 + AppSpacing.space6,
                fit: BoxFit.contain,
              ),
            ),
          ),
          const SizedBox(height: AppSpacing.space4),
          ..._contenido(),
        ],
      ),
    );
  }

  List<Widget> _contenido() {
    return switch (_bloc.estado) {
      BusquedaVisualInicial() || BusquedaVisualBuscando() => [
          const Center(child: CircularProgressIndicator()),
          const SizedBox(height: AppSpacing.space3),
          Center(child: Text('Analizando tu foto…', style: AppTypography.caption)),
        ],
      BusquedaVisualError(:final mensaje) => [
          Container(
            padding: const EdgeInsets.all(AppSpacing.space4),
            decoration: BoxDecoration(color: AppColors.rose50, borderRadius: AppRadius.radiusMedium),
            child: Text(mensaje, style: AppTypography.body.copyWith(color: AppColors.rose800)),
          ),
          const SizedBox(height: AppSpacing.space4),
          OutlinedButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Elegir otra foto'),
          ),
        ],
      BusquedaVisualResultados(:final respuesta) => _resultados(respuesta),
    };
  }

  List<Widget> _resultados(BusquedaVisualRespuestaDto respuesta) {
    final atributos = respuesta.atributosReconocidos;
    return [
      Text('RECONOCIMOS', style: AppTypography.labelSmall),
      const SizedBox(height: AppSpacing.space2),
      Wrap(
        spacing: AppSpacing.space2,
        runSpacing: AppSpacing.space2,
        children: [
          for (final chip in atributos.chips)
            Chip(
              label: Text(chip, style: AppTypography.caption),
              backgroundColor: AppColors.secondaryLight,
              side: const BorderSide(color: AppColors.secondaryBorder),
              visualDensity: VisualDensity.compact,
            ),
        ],
      ),
      const SizedBox(height: AppSpacing.space4),
      if (respuesta.resultados.isEmpty) ..._sinResultados(atributos) else
        for (final item in respuesta.resultados) _tarjeta(item),
    ];
  }

  List<Widget> _sinResultados(AtributosVisualesDto atributos) {
    final texto = atributos.textoParaBuscar;
    return [
      Text('No encontramos prendas parecidas en esta tienda.', style: AppTypography.body),
      if (texto.isNotEmpty) ...[
        const SizedBox(height: AppSpacing.space4),
        FilledButton(
          key: const Key('btn-buscar-texto-sugerido'),
          onPressed: () => Navigator.pop(context, texto),
          child: Text('Buscar «$texto»', overflow: TextOverflow.ellipsis),
        ),
      ],
    ];
  }

  Widget _tarjeta(ResultadoVisualDto item) {
    return InkWell(
      key: Key('resultado-visual-${item.idProducto}'),
      onTap: () => _abrirDetalle(item),
      child: Container(
        margin: const EdgeInsets.only(bottom: AppSpacing.space3),
        padding: const EdgeInsets.all(AppSpacing.space3),
        decoration: BoxDecoration(
          border: Border.all(color: AppColors.slate200),
          borderRadius: AppRadius.radiusMedium,
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ClipRRect(
              borderRadius: AppRadius.radiusSmall,
              child: SizedBox(
                width: AppSpacing.space7,
                height: AppSpacing.space7 + AppSpacing.space4,
                child: widget.habilitarImagenesRed && item.imagenUrl != null
                    ? Image.network(
                        item.imagenUrl!,
                        fit: BoxFit.cover,
                        errorBuilder: (_, _, _) => const ColoredBox(color: AppColors.slate100),
                      )
                    : const ColoredBox(color: AppColors.slate100),
              ),
            ),
            const SizedBox(width: AppSpacing.space3),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(item.nombre, style: AppTypography.bodyMedium, maxLines: 2, overflow: TextOverflow.ellipsis),
                  const SizedBox(height: AppSpacing.space1),
                  Wrap(
                    spacing: AppSpacing.space3,
                    children: [
                      Text(formatoImporte(item.precio, item.moneda), style: AppTypography.body),
                      Text('${item.puntuacion}% parecido',
                          style: AppTypography.caption.copyWith(color: AppColors.secondaryDark)),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.space1),
                  Text('Coincide en ${item.textoCoincidencias}',
                      style: AppTypography.caption, maxLines: 2, overflow: TextOverflow.ellipsis),
                  const SizedBox(height: AppSpacing.space1),
                  Text(
                    item.disponible ? '${item.stockTotal} en tiendas' : 'Agotada en tiendas',
                    style: AppTypography.caption.copyWith(
                      color: item.disponible ? AppColors.emerald700 : AppColors.slate500,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
