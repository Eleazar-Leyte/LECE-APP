import 'package:material_ui/material_ui.dart';

import '../../core/network/api_client.dart';
import '../../data/models/user_info.dart';

class ProduccionScreen extends StatefulWidget {
  final UserInfo userInfo;
  const ProduccionScreen({super.key, required this.userInfo});

  @override
  State<ProduccionScreen> createState() => _ProduccionScreenState();
}

class _ProduccionScreenState extends State<ProduccionScreen> {
  final _formKey = GlobalKey<FormState>();

  final _folioController = TextEditingController();
  final _telefonoController = TextEditingController();
  final _serieController = TextEditingController();
  final _tipoTareaController = TextEditingController();

  String _tecnologia = 'fibra_optica';
  bool _isLoading = false;

  Future<void> _guardar() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _isLoading = true);

    try {
      final now = DateTime.now();
      final fechaFormateada =
          "${now.day.toString().padLeft(2, '0')}/${now.month.toString().padLeft(2, '0')}/${now.year}";

      final payload = {
        "area": widget.userInfo.areaName,
        "cope": widget.userInfo.cope,
        "registros": [
          {
            "tipo_produccion": _tecnologia,
            "exp_tecnico": widget.userInfo.name,
            "tecnico_id": 1,
            "folio_pisa": _folioController.text.trim(),
            "telefono": _telefonoController.text.trim(),
            "tipo_tarea": _tipoTareaController.text.trim().toUpperCase(),
            "numero_serie": _serieController.text.trim(),
            "modelo":
                "Desconocido", // La API lo sobreescribirá con el modelo real
            "fecha_posteo": fechaFormateada,
          },
        ],
      };

      final response = await ApiClient.instance.post(
        '/produccion/guardar',
        data: payload,
      );

      if (!mounted) return;

      if (response.statusCode == 207) {
        final errores = response.data['detail']['errores'];
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error: ${errores[0]}'),
            backgroundColor: Colors.orange,
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Producción registrada con éxito'),
            backgroundColor: Colors.green,
          ),
        );
        _folioController.clear();
        _telefonoController.clear();
        _serieController.clear();
        _tipoTareaController.clear();
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error: $e'), backgroundColor: Colors.red),
      );
    } finally {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Registrar Producción'),
        backgroundColor: const Color(0xFF013B3D),
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Form(
          key: _formKey,
          child: Column(
            children: [
              // --- ENCABEZADO DE CONTEXTO ---
              Container(
                padding: const EdgeInsets.all(15),
                decoration: BoxDecoration(
                  color: const Color(0xFFE4EFEC),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Área:',
                          style: TextStyle(fontSize: 12, color: Colors.grey),
                        ),
                        Text(
                          widget.userInfo.areaName,
                          style: const TextStyle(
                            fontWeight: FontWeight.bold,
                            color: Color(0xFF013B3D),
                          ),
                        ),
                      ],
                    ),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'COPE:',
                          style: TextStyle(fontSize: 12, color: Colors.grey),
                        ),
                        Text(
                          widget.userInfo.cope.isNotEmpty
                              ? widget.userInfo.cope
                              : 'No asignado',
                          style: const TextStyle(
                            fontWeight: FontWeight.bold,
                            color: Color(0xFF013B3D),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),

              // --- FORMULARIO ---
              DropdownButtonFormField<String>(
                initialValue: _tecnologia,
                decoration: const InputDecoration(
                  labelText: 'Tecnología',
                  border: OutlineInputBorder(),
                ),
                items: const [
                  DropdownMenuItem(
                    value: 'fibra_optica',
                    child: Text('Fibra Óptica'),
                  ),
                  DropdownMenuItem(value: 'cobre', child: Text('Cobre')),
                  DropdownMenuItem(value: 'quejas', child: Text('Quejas')),
                ],
                onChanged: (val) => setState(() => _tecnologia = val!),
              ),
              const SizedBox(height: 15),

              TextFormField(
                controller: _tipoTareaController,
                decoration: const InputDecoration(
                  labelText: 'Tipo de Tarea',
                  border: OutlineInputBorder(),
                ),
                textCapitalization: TextCapitalization.characters,
                validator: (v) => v == null || v.isEmpty ? 'Requerido' : null,
              ),
              const SizedBox(height: 15),

              TextFormField(
                controller: _folioController,
                decoration: const InputDecoration(
                  labelText: 'Folio Pisa',
                  border: OutlineInputBorder(),
                ),
                validator: (v) => v == null || v.isEmpty ? 'Requerido' : null,
              ),
              const SizedBox(height: 15),

              TextFormField(
                controller: _telefonoController,
                keyboardType: TextInputType.phone,
                decoration: const InputDecoration(
                  labelText: 'Teléfono',
                  border: OutlineInputBorder(),
                ),
                validator: (v) => v == null || v.isEmpty ? 'Requerido' : null,
              ),
              const SizedBox(height: 15),

              TextFormField(
                controller: _serieController,
                decoration: const InputDecoration(
                  labelText: 'Número de Serie',
                  border: OutlineInputBorder(),
                ),
                validator: (v) => v == null || v.isEmpty ? 'Requerido' : null,
              ),
              const SizedBox(height: 25),

              SizedBox(
                width: double.infinity,
                height: 50,
                child: ElevatedButton(
                  onPressed: _isLoading ? null : _guardar,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF8BC34A),
                    foregroundColor: Colors.white,
                  ),
                  child: _isLoading
                      ? const CircularProgressIndicator(color: Colors.white)
                      : const Text(
                          'Guardar Registro',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
