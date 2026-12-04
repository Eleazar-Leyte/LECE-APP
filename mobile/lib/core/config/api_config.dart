class ApiConfig {
  static const String baseUrl = 'http://192.168.1.115:8000';
  static const String loginEndpoint = '/login';

  static String get loginUrl => '$baseUrl$loginEndpoint';
}
