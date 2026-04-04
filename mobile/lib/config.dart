/// API bağlantı ayarları
///
/// Kullanım:
///  - Android emülatör: 10.0.2.2 (host makinenin loopback adresi)
///  - iOS simülatör: localhost
///  - Gerçek cihaz: geliştirme makinesinin yerel IP adresi (örn. 192.168.1.x)

const String kApiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000',
);
