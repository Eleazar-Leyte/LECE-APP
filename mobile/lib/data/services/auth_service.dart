import 'package:dio/dio.dart';

import '../../core/config/api_config.dart';
import '../../core/storage/secure_storage.dart';
import '../models/user_info.dart';

class AuthException implements Exception {
  final String message;
  AuthException(this.message);
  @override
  String toString() => message;
}

class AuthService {
  final Dio _dio = Dio(
    BaseOptions(
      connectTimeout: const Duration(seconds: 30),
      receiveTimeout: const Duration(seconds: 30),
    ),
  );

  Future<AuthSession> login({
    required String username,
    required String password,
  }) async {
    try {
      final response = await _dio.post(
        ApiConfig.loginUrl,
        data: {'username': username, 'password': password},
        options: Options(contentType: Headers.formUrlEncodedContentType),
      );

      if (response.statusCode == 200) {
        final Map<String, dynamic> responseData = response.data;

        if (responseData['user_info'] == null ||
            responseData['access_token'] == null) {
          throw AuthException('Formato de respuesta del servidor inválido');
        }

        final session = AuthSession.fromJson(responseData);
        await SecureStorage.saveToken(session.accessToken);
        return session;
      }

      throw AuthException(
        'Error de autenticación. Código: ${response.statusCode}',
      );
    } on DioException catch (e) {
      if (e.type == DioExceptionType.connectionTimeout ||
          e.type == DioExceptionType.receiveTimeout) {
        throw AuthException('El servidor tardó demasiado en responder');
      } else if (e.type == DioExceptionType.connectionError) {
        throw AuthException(
          'Error de conexión con el servidor. Verifique su red.',
        );
      } else if (e.response != null) {
        final errorData = e.response?.data;
        final errorMsg = errorData is Map && errorData.containsKey('detail')
            ? errorData['detail'].toString()
            : 'Credenciales incorrectas';
        throw AuthException(errorMsg);
      } else {
        throw AuthException('Error inesperado de red.');
      }
    } catch (e) {
      throw AuthException('No fue posible completar la autenticación.');
    }
  }
}
