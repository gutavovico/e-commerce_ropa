import 'package:flutter/material.dart';

import 'package:ec_mobile/src/core/moneda.dart';
import 'package:ec_mobile/src/core/theme/app_theme.dart';

import '../datos/outfits_dto.dart';
import 'outfits_bloc.dart';

/// CU-I03 · «Completa el look» en el detalle de prenda (AC-1/AC-2). Sin looks no se muestra (AC-4).
/// `alAbrirPrenda` abre el detalle de otra prenda del look (AC-7).
class SeccionCompletaElLook extends StatefulWidget {
  final int idProducto;
  final OutfitsBloc bloc;
  final ValueChanged<int> alAbrirPrenda;
  final bool habilitarImagenesRed;

  const SeccionCompletaElLook({
    super.key,
    required this.idProducto,
    required this.bloc,
    required this.alAbrirPrenda,
    this.habilitarImagenesRed = true,
  });

  @override
  State<SeccionCompletaElLook> createState() => _SeccionCompletaElLookState();
}

class _SeccionCompletaElLookState extends State<SeccionCompletaElLook> {
  @override
  void initState() {
    super.initState();
    widget.bloc.addListener(_alCambiar);
    widget.bloc.cargar(widget.idProducto);
  }

  void _alCambiar() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    widget.bloc.removeListener(_alCambiar);
    super.dispose();
  }

  void _abrirHoja(LookDto look) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (_) => HojaAnadirLook(look: look, bloc: widget.bloc),
    );
  }

  @override
  Widget build(BuildContext context) {
    final estado = widget.bloc.estado;
    if (estado is! OutfitsListos || estado.looks.isEmpty) return const SizedBox.shrink();

    return Column(
      key: const Key('seccion-completa-el-look'),
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: AppSpacing.space5),
        Text('COMPLETA EL LOOK', style: AppTypography.labelSmall),
        const SizedBox(height: AppSpacing.space3),
        for (var i = 0; i < estado.looks.length; i++) _tarjeta(estado.looks[i], i),
      ],
    );
  }

  Widget _tarjeta(LookDto look, int indice) {
    return Container(
      key: Key('look-$indice'),
      margin: const EdgeInsets.only(bottom: AppSpacing.space3),
      padding: const EdgeInsets.all(AppSpacing.space3),
      decoration: BoxDecoration(
        border: Border.all(color: AppColors.slate200),
        borderRadius: AppRadius.radiusMedium,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (look.curado)
            Text(
              'PROPUESTO POR LA TIENDA${look.nombre != null ? ' · ${look.nombre}' : ''}',
              style: AppTypography.labelSmall.copyWith(color: AppColors.secondaryDark),
            ),
          const SizedBox(height: AppSpacing.space2),
          SizedBox(
            height: AppSpacing.space7 * 2 + AppSpacing.space6,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: look.prendas.length,
              separatorBuilder: (_, _) => const SizedBox(width: AppSpacing.space3),
              itemBuilder: (_, i) => _prenda(look.prendas[i], look.moneda),
            ),
          ),
          for (final m in look.motivos)
            Text('· $m', style: AppTypography.caption),
          const SizedBox(height: AppSpacing.space2),
          Wrap(children: [
            Text('Total del look: ${formatoImporte(look.total, look.moneda)}', style: AppTypography.bodyMedium),
          ]),
          const SizedBox(height: AppSpacing.space2),
          if (widget.bloc.haySesion)
            SizedBox(
              width: double.infinity,
              child: OutlinedButton(
                key: Key('btn-anadir-look-$indice'),
                onPressed: () => _abrirHoja(look),
                child: const Text('Añadir el look a la bolsa'),
              ),
            )
          else
            Text('Inicia sesión para añadir el look a la bolsa.', style: AppTypography.caption),
        ],
      ),
    );
  }

  Widget _prenda(PrendaLookDto p, String moneda) {
    final ancho = AppSpacing.space7 + AppSpacing.space6;
    return InkWell(
      key: Key('prenda-look-${p.idProducto}'),
      onTap: p.idProducto == widget.idProducto ? null : () => widget.alAbrirPrenda(p.idProducto),
      child: SizedBox(
        width: ancho,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ClipRRect(
              borderRadius: AppRadius.radiusSmall,
              child: SizedBox(
                width: ancho,
                height: AppSpacing.space7 + AppSpacing.space5,
                child: widget.habilitarImagenesRed && p.imagenUrl != null
                    ? Image.network(p.imagenUrl!, fit: BoxFit.cover,
                        errorBuilder: (_, _, _) => const ColoredBox(color: AppColors.slate100))
                    : const ColoredBox(color: AppColors.slate100),
              ),
            ),
            Text(textoRolOutfit[p.rol] ?? p.rol, style: AppTypography.caption, maxLines: 1, overflow: TextOverflow.ellipsis),
            Text(p.nombre, style: AppTypography.caption, maxLines: 1, overflow: TextOverflow.ellipsis),
            Wrap(children: [Text(formatoImporte(p.precio, moneda), style: AppTypography.caption)]),
          ],
        ),
      ),
    );
  }
}

/// Hoja «Añadir el look a la bolsa» (AC-5): talla y color por prenda, preseleccionados con el asesor (CU-I02).
class HojaAnadirLook extends StatefulWidget {
  final LookDto look;
  final OutfitsBloc bloc;

  const HojaAnadirLook({super.key, required this.look, required this.bloc});

  @override
  State<HojaAnadirLook> createState() => _HojaAnadirLookState();
}

class _HojaAnadirLookState extends State<HojaAnadirLook> {
  late final Map<int, int?> _elecciones = {
    for (final p in widget.look.prendas) p.idProducto: p.variantePorDefecto?.idVariante,
  };
  bool _anadiendo = false;
  List<ResultadoPrendaBolsa>? _resultado;

  Future<void> _confirmar() async {
    final prendas = [
      for (final p in widget.look.prendas)
        if (_elecciones[p.idProducto] != null)
          (idProducto: p.idProducto, nombre: p.nombre, idVariante: _elecciones[p.idProducto]!),
    ];
    if (prendas.isEmpty) return;
    setState(() => _anadiendo = true);
    final r = await widget.bloc.anadirLook(prendas);
    if (mounted) {
      setState(() {
        _anadiendo = false;
        _resultado = r;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final resultado = _resultado;
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.only(
          left: AppSpacing.space4,
          right: AppSpacing.space4,
          top: AppSpacing.space4,
          bottom: MediaQuery.of(context).viewInsets.bottom + AppSpacing.space4,
        ),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Añadir el look a la bolsa', style: AppTypography.h3),
              const SizedBox(height: AppSpacing.space3),
              for (final p in widget.look.prendas) _selector(p),
              const SizedBox(height: AppSpacing.space3),
              if (resultado != null) ...[
                Text('${resultado.where((r) => r.ok).length} de ${resultado.length} prendas añadidas a la bolsa.',
                    key: const Key('resultado-look'), style: AppTypography.bodyMedium),
                for (final f in resultado.where((r) => !r.ok))
                  Text('${f.nombre}: ${f.mensaje}', style: AppTypography.caption.copyWith(color: AppColors.rose700)),
                const SizedBox(height: AppSpacing.space3),
                FilledButton(onPressed: () => Navigator.pop(context), child: const Text('Listo')),
              ] else
                FilledButton(
                  key: const Key('btn-confirmar-look'),
                  onPressed: _anadiendo ? null : _confirmar,
                  child: Text(_anadiendo ? 'Añadiendo…' : 'Confirmar'),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _selector(PrendaLookDto p) {
    final disponibles = p.disponibles;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.space3),
      child: disponibles.isEmpty
          ? Text('${p.nombre}: sin tallas disponibles', style: AppTypography.caption)
          : DropdownButtonFormField<int?>(
              key: Key('selector-look-${p.idProducto}'),
              initialValue: _elecciones[p.idProducto],
              isExpanded: true,
              decoration: InputDecoration(labelText: p.nombre),
              items: [
                const DropdownMenuItem<int?>(value: null, child: Text('No añadir esta prenda')),
                for (final v in disponibles)
                  DropdownMenuItem<int?>(
                    value: v.idVariante,
                    child: Text('${v.talla} · ${v.color}${v.idTalla == p.idTallaRecomendada ? ' (tu talla)' : ''}',
                        overflow: TextOverflow.ellipsis),
                  ),
              ],
              onChanged: (v) => setState(() => _elecciones[p.idProducto] = v),
            ),
    );
  }
}
