import 'package:flutter/material.dart';

import 'lista_deseos_bloc.dart';

/// Pulsa el corazón con la lista compartida y avisa con un SnackBar (CU-I05).
Future<void> alternarDeseo(
  BuildContext context,
  int idProducto, {
  required String? token,
  int? idTalla,
  ListaDeseosBloc? bloc,
}) async {
  final lista = bloc ?? ListaDeseosBloc.instancia;
  final mensajero = ScaffoldMessenger.maybeOf(context);
  String texto;
  try {
    switch (await lista.alternar(idProducto, token: token, idTalla: idTalla)) {
      case ResultadoDeseo.anadido:
        texto = 'Guardada en tu lista de deseos: te avisaremos si vuelve tu talla o baja de precio.';
      case ResultadoDeseo.quitado:
        texto = 'Prenda quitada de tu lista de deseos.';
      case ResultadoDeseo.sinSesion:
        texto = 'Inicia sesión para guardar prendas en tu lista de deseos.';
    }
  } catch (e) {
    texto = '$e';
  }
  mensajero
    ?..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(texto), duration: const Duration(seconds: 3)));
}

/// Corazón que refleja la lista de deseos compartida.
class BotonDeseo extends StatelessWidget {
  final int idProducto;
  final String? token;
  final int? Function()? idTalla;
  final double tamano;
  final Color colorVacio;
  final ListaDeseosBloc? bloc;

  const BotonDeseo({
    super.key,
    required this.idProducto,
    required this.token,
    this.idTalla,
    this.tamano = 18,
    this.colorVacio = Colors.black,
    this.bloc,
  });

  @override
  Widget build(BuildContext context) {
    final lista = bloc ?? ListaDeseosBloc.instancia;
    return ListenableBuilder(
      listenable: lista,
      builder: (context, _) {
        final guardada = lista.contiene(idProducto);
        return IconButton(
          key: ValueKey('deseo-$idProducto'),
          visualDensity: VisualDensity.compact,
          tooltip: guardada ? 'Quitar de mi lista de deseos' : 'Guardar en mi lista de deseos',
          icon: Icon(
            guardada ? Icons.favorite : Icons.favorite_border,
            color: guardada ? const Color(0xFF991B1B) : colorVacio,
            size: tamano,
          ),
          onPressed: () => alternarDeseo(context, idProducto, token: token, idTalla: idTalla?.call(), bloc: lista),
        );
      },
    );
  }
}
