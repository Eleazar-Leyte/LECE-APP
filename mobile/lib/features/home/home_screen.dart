import 'package:material_ui/material_ui.dart';

import '../../core/storage/secure_storage.dart';
import '../../data/models/user_info.dart';
import '../auth/login_screen.dart';
import '../../features/almacen/almacen_tecnico_screen.dart';
import '../../features/produccion/produccion_screen.dart';
import '../../features/montaje/montaje_screen.dart';

class HomeScreen extends StatelessWidget {
  final UserInfo userInfo;

  const HomeScreen({super.key, required this.userInfo});

  static const Color primaryColor = Color(0xFF013B3D);
  static const Color accentColor = Color(0xFF8BC34A);
  static const Color backgroundColor = Color(0xFFF4F7F7);

  // Se conservan los mismos módulos, identificadores y permisos
  // definidos originalmente en MenuAdmin de Python.
  static final List<Map<String, dynamic>> menuItems = [
    {
      'id': 'personal',
      'icon': Icons.groups_rounded,
      'title': 'Personal',
      'description': 'Gestión del personal operativo',
      'roles': ['Admin', 'Personal Administrativo'],
    },
    {
      'id': 'personal_admin',
      'icon': Icons.business_center_rounded,
      'title': 'Personal Administrativo',
      'description': 'Gestión de oficinas y supervisores',
      'roles': ['Admin'],
    },
    {
      'id': 'almacen',
      'icon': Icons.inventory_2_rounded,
      'title': 'Almacén',
      'description': 'Gestión de inventario y materiales',
      'roles': ['Admin', 'Personal Técnico'],
    },
    {
      'id': 'produccion',
      'icon': Icons.factory_rounded,
      'title': 'Producción',
      'description': 'Seguimiento de procesos productivos',
      'roles': ['Admin', 'Personal Técnico'],
    },
    {
      'id': 'montaje',
      'icon': Icons.handyman_rounded,
      'title': 'Montaje',
      'description': 'Gestión de ensamblaje final',
      'roles': ['Admin', 'Personal Técnico'],
    },
    {
      'id': 'reportes',
      'icon': Icons.analytics_rounded,
      'title': 'Reportes',
      'description': 'Generar análisis detallados',
      'roles': ['Admin', 'Personal Administrativo'],
    },
    {
      'id': 'config',
      'icon': Icons.settings_rounded,
      'title': 'Configuración',
      'description': 'Ajustes del sistema',
      'roles': ['Admin'],
    },
    {
      'id': 'users',
      'icon': Icons.manage_accounts_rounded,
      'title': 'Usuarios',
      'description': 'Administración de usuarios',
      'roles': ['Admin'],
    },
  ];

  List<Map<String, dynamic>> get availableMenuItems {
    return menuItems.where((item) {
      final roles = item['roles'] as List<String>;
      return roles.contains(userInfo.rol);
    }).toList();
  }

  Future<void> _logout(BuildContext context) async {
    await SecureStorage.deleteToken();

    if (!context.mounted) return;

    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (route) => false,
    );
  }

  void _openModule(BuildContext context, Map<String, dynamic> item) {
    final String moduleId = item['id'];
    Widget destination;

    switch (moduleId) {
      case 'almacen':
        destination = AlmacenTecnicoScreen(userInfo: userInfo);
        break;
      case 'produccion':
        destination = ProduccionScreen(userInfo: userInfo);
        break;
      case 'montaje':
        destination = MontajeScreen(userInfo: userInfo);
        break;
      default:
        destination = ModulePlaceholderScreen(
          title: item['title'],
          moduleId: moduleId,
          userInfo: userInfo,
        );
    }

    Navigator.push(context, MaterialPageRoute(builder: (_) => destination));
  }

  @override
  Widget build(BuildContext context) {
    final items = availableMenuItems;
    final isTablet = MediaQuery.sizeOf(context).width >= 650;

    return Scaffold(
      backgroundColor: backgroundColor,
      body: SafeArea(
        child: CustomScrollView(
          physics: const BouncingScrollPhysics(),
          slivers: [
            // Encabezado corporativo.
            SliverToBoxAdapter(child: _buildHeader(context)),

            // Título de la sección.
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(20, 28, 20, 16),
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Módulos disponibles',
                            style: TextStyle(
                              fontSize: 21,
                              fontWeight: FontWeight.bold,
                              color: primaryColor,
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            'Selecciona el área de trabajo que necesitas.',
                            style: TextStyle(
                              fontSize: 12,
                              color: Colors.grey.shade600,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 11,
                        vertical: 7,
                      ),
                      decoration: BoxDecoration(
                        color: const Color(0xFFE4EFEC),
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Text(
                        '${items.length} módulos',
                        style: const TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.bold,
                          color: primaryColor,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),

            // En móvil: lista horizontal de tarjetas.
            // En tablet: cuadrícula de dos columnas.
            if (!isTablet)
              SliverPadding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                sliver: SliverList(
                  delegate: SliverChildBuilderDelegate((context, index) {
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: _buildModuleCard(
                        context,
                        items[index],
                        isGrid: false,
                      ),
                    );
                  }, childCount: items.length),
                ),
              )
            else
              SliverPadding(
                padding: const EdgeInsets.symmetric(horizontal: 20),
                sliver: SliverGrid(
                  gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: 2,
                    crossAxisSpacing: 14,
                    mainAxisSpacing: 14,
                    childAspectRatio: 2.1,
                  ),
                  delegate: SliverChildBuilderDelegate((context, index) {
                    return _buildModuleCard(
                      context,
                      items[index],
                      isGrid: true,
                    );
                  }, childCount: items.length),
                ),
              ),

            // Pie de página.
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 28, 16, 24),
                child: Column(
                  children: [
                    Container(height: 1, color: const Color(0xFFE0E8E7)),
                    const SizedBox(height: 16),
                    Text(
                      'Sistema de Cuadre de Materiales',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: Colors.grey.shade600,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Versión 1.0 · © 2024',
                      style: TextStyle(
                        fontSize: 11,
                        color: Colors.grey.shade500,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // Encabezado de usuario.
  Widget _buildHeader(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(22, 18, 22, 28),
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF013B3D), Color(0xFF075653)],
        ),
        borderRadius: BorderRadius.only(
          bottomLeft: Radius.circular(28),
          bottomRight: Radius.circular(28),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Row(
                children: [
                  Icon(
                    Icons.grid_view_rounded,
                    color: Color(0xFFB9D9CE),
                    size: 19,
                  ),
                  SizedBox(width: 8),
                  Text(
                    'LECE  |  SISTEMA DE GESTIÓN',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 0.7,
                    ),
                  ),
                ],
              ),
              IconButton(
                tooltip: 'Cerrar sesión',
                onPressed: () => _logout(context),
                icon: const Icon(Icons.logout_rounded, color: Colors.white),
                style: IconButton.styleFrom(
                  backgroundColor: Colors.white.withValues(alpha: 0.12),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
              ),
            ],
          ),

          const SizedBox(height: 22),

          Row(
            children: [
              Container(
                width: 58,
                height: 58,
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(
                    color: Colors.white.withValues(alpha: 0.25),
                  ),
                ),
                child: const Icon(
                  Icons.person_rounded,
                  size: 34,
                  color: Colors.white,
                ),
              ),

              const SizedBox(width: 14),

              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Bienvenido de nuevo',
                      style: TextStyle(
                        color: Colors.white.withValues(alpha: 0.75),
                        fontSize: 12,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      userInfo.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),

          const SizedBox(height: 20),

          Container(
            padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 11),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.09),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              children: [
                const Icon(
                  Icons.business_rounded,
                  color: Color(0xFFB9D9CE),
                  size: 18,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    userInfo.areaName,
                    style: const TextStyle(color: Colors.white, fontSize: 12),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 6,
                  ),
                  decoration: BoxDecoration(
                    color: accentColor,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    userInfo.rol,
                    style: const TextStyle(
                      color: Color(0xFF173B20),
                      fontSize: 10,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // Tarjeta de módulo.
  Widget _buildModuleCard(
    BuildContext context,
    Map<String, dynamic> item, {
    required bool isGrid,
  }) {
    final icon = item['icon'] as IconData;

    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => _openModule(context, item),
        child: Container(
          padding: const EdgeInsets.all(15),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: const Color(0xFFE6ECEB)),
          ),
          child: Row(
            children: [
              Container(
                width: 52,
                height: 52,
                decoration: BoxDecoration(
                  color: const Color(0xFFE8F1EF),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Icon(icon, size: 27, color: primaryColor),
              ),

              const SizedBox(width: 14),

              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item['title'],
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.bold,
                        color: primaryColor,
                      ),
                    ),
                    const SizedBox(height: 5),
                    Text(
                      item['description'],
                      maxLines: isGrid ? 1 : 2,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 11,
                        height: 1.3,
                        color: Colors.grey.shade600,
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(width: 8),

              Icon(
                Icons.chevron_right_rounded,
                color: Colors.grey.shade400,
                size: 23,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// Pantalla provisional para los módulos todavía no desarrollados.
class ModulePlaceholderScreen extends StatelessWidget {
  final String title;
  final String moduleId;
  final UserInfo userInfo;

  const ModulePlaceholderScreen({
    super.key,
    required this.title,
    required this.moduleId,
    required this.userInfo,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(title),
        backgroundColor: const Color(0xFF013B3D),
        foregroundColor: Colors.white,
      ),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(
                Icons.construction_rounded,
                size: 65,
                color: Color(0xFF013B3D),
              ),
              const SizedBox(height: 18),
              Text(
                title,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 10),
              const Text(
                'Este módulo se encuentra en desarrollo.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 22),
              ElevatedButton.icon(
                onPressed: () => Navigator.pop(context),
                icon: const Icon(Icons.arrow_back),
                label: const Text('Volver al menú'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
