class UserInfo {
  final String name;
  final String rol;
  final dynamic area;
  final String areaName;
  final String cope;

  const UserInfo({
    required this.name,
    required this.rol,
    required this.area,
    required this.areaName,
    required this.cope,
  });

  factory UserInfo.fromJson(Map<String, dynamic> json) {
    final area = json['area'];

    return UserInfo(
      name: json['name'].toString(),
      rol: json['rol'].toString(),
      area: area,
      areaName: json['area_name']?.toString() ?? 'Área $area',
      cope: json['cope']?.toString() ?? '',
    );
  }
}

class AuthSession {
  final UserInfo userInfo;
  final String accessToken;

  const AuthSession({required this.userInfo, required this.accessToken});

  factory AuthSession.fromJson(Map<String, dynamic> json) {
    return AuthSession(
      userInfo: UserInfo.fromJson(Map<String, dynamic>.from(json['user_info'])),
      accessToken: json['access_token'].toString(),
    );
  }
}
