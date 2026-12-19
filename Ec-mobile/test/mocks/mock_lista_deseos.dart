// CU-I05 · Payloads literales de `/api/v1/lista-deseos` (pruebas-multitenant, cliente de FASHION STORE).
import 'package:ec_mobile/src/modulos/catalogo/cu_i05_lista_deseos/datos/lista_deseos_api.dart';
import 'package:ec_mobile/src/modulos/catalogo/cu_i05_lista_deseos/datos/lista_deseos_dto.dart';

const deseoLiteral = '''
{
  "id_producto": 1,
  "nombre": "Vestido plisado en seda natural",
  "imagen_url": "https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=800&auto=format&fit=crop&q=80",
  "id_talla": 8,
  "talla": "38",
  "precio_referencia": "756.50",
  "precio_actual": "756.50",
  "moneda": "BOB",
  "con_stock": true,
  "alertas": true,
  "creado_en": "2026-12-18T06:25:42.846327-04:00"
}''';

/// La misma prenda más otra que bajó de precio y está agotada (mismo formato).
const listaLiteral = '''
{
  "alertas_activas": true,
  "items": [
    $deseoLiteral,
    {
      "id_producto": 4,
      "nombre": "Blazer sastre de lana fría",
      "imagen_url": null,
      "id_talla": null,
      "talla": null,
      "precio_referencia": "1200.00",
      "precio_actual": "960.00",
      "moneda": "BOB",
      "con_stock": false,
      "alertas": false,
      "creado_en": "2026-12-18T06:30:00.000000-04:00"
    }
  ]
}''';

/// API falsa en memoria con el comportamiento del backend.
class ListaDeseosApiFalsa implements ListaDeseosApi {
  final List<int> guardadas = [];
  final List<int> quitadas = [];
  final List<int> idsIniciales;
  ListaDeseosDto? listaInicial;
  ListaDeseosException? fallo;
  final List<(int, bool)> alertasCambiadas = [];
  bool? alertasTodasValor;

  ListaDeseosApiFalsa({this.idsIniciales = const [], this.listaInicial});

  @override
  Future<List<int>> ids({required String token}) async => idsIniciales;

  @override
  Future<ListaDeseosDto> lista({required String token}) async {
    if (fallo != null) throw fallo!;
    return listaInicial!;
  }

  @override
  Future<DeseoDto> guardar(int idProducto, {int? idTalla, required String token}) async {
    if (fallo != null) throw fallo!;
    guardadas.add(idProducto);
    return listaInicial?.items.first ?? const DeseoDto(
        idProducto: 1, nombre: 'x', precioReferencia: '1', precioActual: '1', moneda: 'BOB', conStock: true, alertas: true);
  }

  @override
  Future<void> quitar(int idProducto, {required String token}) async => quitadas.add(idProducto);

  @override
  Future<DeseoDto> alertas(int idProducto, bool alertas, {required String token}) async {
    alertasCambiadas.add((idProducto, alertas));
    return listaInicial!.items.firstWhere((i) => i.idProducto == idProducto).conAlertas(alertas);
  }

  @override
  Future<bool> alertasTodas(bool alertas, {required String token}) async {
    alertasTodasValor = alertas;
    return alertas;
  }
}
