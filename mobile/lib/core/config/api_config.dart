class ApiConfig {
  static const String baseUrl = String.fromEnvironment(
    'API_URL',
    defaultValue: 'https://lece-app-production.up.railway.app',
  );
  static const String loginEndpoint = '/login';
  static String get loginUrl => '$baseUrl$loginEndpoint';
}
