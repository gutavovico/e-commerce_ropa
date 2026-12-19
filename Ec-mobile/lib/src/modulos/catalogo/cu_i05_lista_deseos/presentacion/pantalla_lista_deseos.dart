import 'package:flutter/material.dart';

import 'package:ec_mobile/src/core/moneda.dart';

import '../datos/lista_deseos_dto.dart';
import 'lista_deseos_bloc.dart';
import '../../cu07_detalle_producto/presentacion/pantallas/pantalla_producto_detalle.dart';

/// CU-I05 · «Mi lista de deseos» (hoja: `BackButton`, sin barra de navegación).
class PantallaListaDeseos extends StatefulWidget {
  final String token;
  final ListaDeseosBloc? bloc;
  const PantallaListaDeseos({super.key, required this.token, this.bloc});

  @override
  State<PantallaListaDeseos> createState() => _PantallaListaDeseosState();
}

class _PantallaListaDeseosState extends State<PantallaListaDeseos> {
  late final ListaDeseosBloc _bloc = widget.bloc ?? ListaDeseosBloc.instancia;
  ListaDeseosDto? _lista;
  String? _error;
  bool _cargando = true;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  Future<void> _cargar() async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final lista = await _bloc.api.lista(token: widget.token);
      _bloc.reemplazar(lista.items.map((i) => i.idProducto));
      if (mounted) setState(() => _lista = lista);
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  void _aviso(String texto) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(texto)));

  Future<void> _quitar(DeseoDto d) async {
    try {
      await _bloc.api.quitar(d.idProducto, token: widget.token);
      _bloc.quitado(d.idProducto);
      setState(() => _lista = ListaDeseosDto(
            alertasActivas: _lista!.alertasActivas,
            items: _lista!.items.where((i) => i.idProducto != d.idProducto).toList(),
          ));
    } catch (e) {
      _aviso('$e');
    }
  }

  Future<void> _alertas(DeseoDto d, bool valor) async {
    try {
      final nuevo = await _bloc.api.alertas(d.idProducto, valor, token: widget.token);
      final items = _lista!.items.map((i) => i.idProducto == nuevo.idProducto ? nuevo : i).toList();
      setState(() => _lista = ListaDeseosDto(alertasActivas: items.any((i) => i.alertas), items: items));
    } catch (e) {
      _aviso('$e');
    }
  }

  Future<void> _todas(bool valor) async {
    try {
      final activas = await _bloc.api.alertasTodas(valor, token: widget.token);
      setState(() => _lista = ListaDeseosDto(
            alertasActivas: activas,
            items: _lista!.items.map((i) => i.conAlertas(valor)).toList(),
          ));
    } catch (e) {
      _aviso('$e');
    }
  }

  /// Abre el detalle de la prenda; al volver se recarga por si la quitó desde allí.
  Future<void> _abrirDetalle(DeseoDto d) async {
    await Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => PantallaProductoDetalle(idProducto: d.idProducto, token: widget.token),
    ));
    if (mounted) await _cargar();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFFAF8F5),
      appBar: AppBar(
        leading: const BackButton(),
        title: const Text('Mi lista de deseos'),
        backgroundColor: Colors.white,
        foregroundColor: Colors.black,
        elevation: 0,
      ),
      body: _cuerpo(),
    );
  }

  Widget _cuerpo() {
    if (_cargando) return const Center(child: CircularProgressIndicator());
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Text(_error!, key: const Key('lista-deseos-error'), textAlign: TextAlign.center),
            const SizedBox(height: 12),
            OutlinedButton(onPressed: _cargar, child: const Text('Reintentar')),
          ]),
        ),
      );
    }
    final lista = _lista!;
    if (lista.items.isEmpty) {
      return const Center(
        key: Key('lista-deseos-vacia'),
        child: Padding(
          padding: EdgeInsets.all(32),
          child: Text(
            'Aún no has guardado ninguna prenda.\nPulsa el corazón en el catálogo o en una prenda para guardarla aquí.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    return RefreshIndicator(
      onRefresh: _cargar,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text(
            'Te avisamos con una notificación cuando vuelva tu talla o baje el precio.',
            style: TextStyle(fontSize: 12, color: Colors.black54),
          ),
          const SizedBox(height: 8),
          SwitchListTile(
            key: const Key('alertas-todas'),
            contentPadding: EdgeInsets.zero,
            title: const Text('Avisarme de todas mis prendas', style: TextStyle(fontSize: 14)),
            value: lista.alertasActivas,
            onChanged: _todas,
          ),
          for (final d in lista.items) _tarjeta(d),
        ],
      ),
    );
  }

  Widget _tarjeta(DeseoDto d) {
    final estadoStock = d.conStock
        ? (d.talla != null ? 'Hay stock de tu talla' : 'Disponible')
        : (d.talla != null ? 'Tu talla está agotada: te avisaremos' : 'Agotada: te avisaremos');
    return Card(
      key: Key('deseo-${d.idProducto}'),
      elevation: 0,
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: BorderSide(color: Colors.grey.shade200)),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: InkWell(
                key: Key('abrir-deseo-${d.idProducto}'),
                borderRadius: BorderRadius.circular(10),
                onTap: () => _abrirDetalle(d),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: SizedBox(
                width: 64,
                height: 80,
                child: d.imagenUrl == null
                    ? Container(color: Colors.grey.shade200)
                    : Image.network(d.imagenUrl!, fit: BoxFit.cover,
                        errorBuilder: (_, _, _) => Container(color: Colors.grey.shade200)),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(d.nombre, maxLines: 2, overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontWeight: FontWeight.w600)),
                  Text(d.talla != null ? 'Talla ${d.talla}' : 'Cualquier talla',
                      style: const TextStyle(fontSize: 12, color: Colors.black54)),
                  const SizedBox(height: 4),
                  Wrap(
                    spacing: 6,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Text(formatoImporte(d.precioActual, d.moneda), style: const TextStyle(fontWeight: FontWeight.w600)),
                      if (d.bajoDePrecio) ...[
                        Text(formatoImporte(d.precioReferencia, d.moneda),
                            style: const TextStyle(fontSize: 12, color: Colors.black38, decoration: TextDecoration.lineThrough)),
                        const Text('Bajó de precio',
                            style: TextStyle(fontSize: 12, color: Color(0xFF047857), fontWeight: FontWeight.w600)),
                      ],
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(estadoStock,
                      style: TextStyle(fontSize: 12, color: d.conStock ? const Color(0xFF047857) : const Color(0xFFB45309))),
                ],
              ),
            ),
                  ],
                ),
              ),
            ),
            Column(
              children: [
                Switch(
                  key: Key('alertas-${d.idProducto}'),
                  value: d.alertas,
                  onChanged: (v) => _alertas(d, v),
                ),
                TextButton(
                  key: Key('quitar-${d.idProducto}'),
                  onPressed: () => _quitar(d),
                  child: const Text('Quitar', style: TextStyle(fontSize: 12)),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
