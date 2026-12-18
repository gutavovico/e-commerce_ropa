import 'dart:io' show Platform;
import 'package:flutter/foundation.dart' show kIsWeb;

/// Configuracion centralizada de red y entornos para Ec-mobile.
class ApiConfig {
  /// URL de produccion en la nube (Render) que opera de forma autonoma
  /// sin requerir conexion por cable a la laptop ni presencia en la misma red local.
  static const String productionUrl = 'https://e-commerce-ropa-4vjn.onrender.com';

  /// Permite sobreescribir la URL base mediante `--dart-define=API_URL=http://...`
  static const String _envApiUrl = String.fromEnvironment('API_URL', defaultValue: '');

  /// URL con la que se compiló el APK (`--dart-define=API_URL`), o vacía en el de producción.
  static String get urlCompilada => _envApiUrl;

  /// Clave publicable de Stripe (`pk_test_...`/`pk_live_...`), vía
  /// `--dart-define=STRIPE_PUBLISHABLE_KEY=pk_test_...`. No es secreta —Stripe la diseña para
  /// vivir en el cliente—, por eso vive aquí y no en el backend, que solo conoce
  /// `STRIPE_SECRET_KEY`. Vacía por defecto: sin ella, `PagoBloc`/`CheckoutPaymentScreen` no
  /// inicializan el SDK de Stripe y usan en su lugar el panel de «modo simulador», que refleja
  /// lo que hace `StripeService` en el backend cuando tampoco tiene `STRIPE_SECRET_KEY` real.
  static const String stripePublishableKey = String.fromEnvironment(
    'STRIPE_PUBLISHABLE_KEY',
    defaultValue: '',
  );

  /// URL personalizada configurada en tiempo de ejecucion
  static String? _customUrl;

  /// Puerto por defecto del backend FastAPI local
  static const int port = 8000;

  /// Permite establecer una URL base personalizada en tiempo de ejecucion
  static void setCustomBaseUrl(String url) {
    _customUrl = url.trim().replaceAll(RegExp(r'/+$'), '');
  }

  /// Restablece la URL base a su valor predeterminado
  static void restablecerUrlPredeterminada() {
    _customUrl = null;
  }

  /// Obtiene la URL base de forma dinamica segun el entorno:
  /// 1. Si existe URL personalizada definida por el usuario, tiene maxima prioridad.
  /// 2. Si se especifico `--dart-define=API_URL=...` en compilacion, se utiliza.
  /// 3. En entorno Web: localhost:8000
  /// 4. En dispositivos moviles (Android / iOS): URL de produccion en la nube por defecto,
  ///    permitiendo que la aplicacion funcione en cualquier celular sin cables ni laptop.
  static String get baseUrl {
    if (_customUrl != null && _customUrl!.isNotEmpty) {
      return _customUrl!;
    }

    if (_envApiUrl.isNotEmpty) {
      return _envApiUrl;
    }

    if (kIsWeb) {
      return 'http://localhost:$port';
    }

    if (Platform.isAndroid || Platform.isIOS) {
      return productionUrl;
    } else if (Platform.isMacOS || Platform.isWindows || Platform.isLinux) {
      return 'http://localhost:$port';
    }

    return productionUrl;
  }

  /// Endpoint de comprobación de salud del backend
  static String get healthEndpoint => '$baseUrl/api/v1/health';

  /// Frontend web de producción (Vercel). Sirve los recursos estáticos del catálogo que la base
  /// de datos guarda como rutas relativas, p. ej. `productos.modelo_ar_url = /ar/<prenda>.png`.
  static const String productionWebUrl = 'https://fashionstorefront.vercel.app';

  /// Permite sobreescribir el origen web con `--dart-define=WEB_URL=http://10.0.2.2:4200`
  /// (emulador Android contra `npm start`), igual que `API_URL` para el backend.
  static const String _envWebUrl = String.fromEnvironment('WEB_URL', defaultValue: '');

  /// Origen contra el que se resuelven las rutas relativas de recursos web (`/ar/...`).
  static String get webBaseUrl {
    if (_envWebUrl.isNotEmpty) return _envWebUrl.replaceAll(RegExp(r'/+$'), '');
    if (kIsWeb) return 'http://localhost:4200';
    if (Platform.isAndroid || Platform.isIOS) return productionWebUrl;
    return 'http://localhost:4200';
  }

  /// Nombre legible de la plataforma detectada
  static String get platformName {
    if (kIsWeb) return 'Web Browser';
    if (Platform.isAndroid) return 'Android (Emulador: 10.0.2.2)';
    if (Platform.isIOS) return 'iOS (Simulador: localhost)';
    if (Platform.isWindows) return 'Windows Desktop';
    if (Platform.isMacOS) return 'macOS Desktop';
    if (Platform.isLinux) return 'Linux Desktop';
    return 'Desconocido';
  }
}
