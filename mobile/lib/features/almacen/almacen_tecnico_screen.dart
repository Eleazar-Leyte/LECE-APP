import 'package:material_ui/material_ui.dart';

import '../../core/network/api_client.dart';
import '../../data/models/user_info.dart';

class AlmacenTecnicoScreen extends StatefulWidget {
  final UserInfo userInfo;
  const AlmacenTecnicoScreen({super.key, required this.userInfo});

  @override
  State<AlmacenTecnicoScreen> createState() => _AlmacenTecnicoScreenState();
}

class _AlmacenTecnicoScreenState extends State<AlmacenTecnicoScreen> {
  bool _isLoading = true;
  Map<String, dynamic> _inventario = {'onts': [], 'modems': [], 'misc': []};

  @override
  void initState() {
    super.initState();
    _cargarInventario();
  }

  Future<void> _cargarInventario() async {
    try {
      // Pasamos el nombre del técnico desde el UserInfo del login
      final response = await ApiClient.instance.get(
        '/almacen/tecnico/inventario?area=${widget.userInfo.areaName}&exp_tecnico=${widget.userInfo.name}',
      );
      setState(() {
        _inventario = response.data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Error al cargar inventario')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Mi Inventario en Custodia'),
          backgroundColor: const Color(0xFF013B3D),
          foregroundColor: Colors.white,
          bottom: const TabBar(
            indicatorColor: Color(0xFF8BC34A),
            tabs: [
              Tab(text: 'ONT'),
              Tab(text: 'MODEM'),
              Tab(text: 'Misceláneo'),
            ],
          ),
        ),
        body: _isLoading
            ? const Center(child: CircularProgressIndicator())
            : TabBarView(
                children: [
                  _buildLista(_inventario['onts']),
                  _buildLista(_inventario['modems']),
                  _buildLista(_inventario['misc']),
                ],
              ),
      ),
    );
  }

  Widget _buildLista(List<dynamic> items) {
    if (items.isEmpty) {
      return const Center(
        child: Text(
          'No tienes equipos en custodia.',
          style: TextStyle(color: Colors.grey),
        ),
      );
    }
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: items.length,
      itemBuilder: (context, index) {
        final item = items[index];
        return Card(
          elevation: 0,
          margin: const EdgeInsets.only(bottom: 10),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
            side: const BorderSide(color: Color(0xFFE6ECEB)),
          ),
          child: ListTile(
            leading: const Icon(Icons.inventory_2, color: Color(0xFF013B3D)),
            title: Text(
              item['modelo'] ?? 'Sin modelo',
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
            subtitle: Text('S/N: ${item['numero_serie']}'),
            trailing: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: const Color(0xFFE4EFEC),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Text(
                '${item['cantidad']} pz',
                style: const TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF013B3D),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}
