import 'package:dio/dio.dart';

import '../config/api_config.dart';
import '../storage/secure_storage.dart';

class ApiClient {
  static final Dio _dio = Dio(
    BaseOptions(
      baseUrl: ApiConfig.baseUrl,
      connectTimeout: const Duration(seconds: 15),
      receiveTimeout: const Duration(seconds: 15),
      headers: {'Content-Type': 'application/json'},
    ),
  );

  static Dio get instance {
    _dio.interceptors.clear();
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          // Inyectar el Token automáticamente en cada petición
          final token = await SecureStorage.getToken();
          if (token != null) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          return handler.next(options);
        },
        onError: (DioException e, handler) {
          // Aquí podríamos manejar si el token expiró (Error 401)
          if (e.response?.statusCode == 401) {
            // Lógica futura: Cerrar sesión automáticamente
          }
          return handler.next(e);
        },
      ),
    );
    return _dio;
  }
}
