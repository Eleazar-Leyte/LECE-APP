import 'package:material_ui/material_ui.dart';

class R20FormDialog extends StatefulWidget {
  final String folio;
  final String telefono;
  final String tecnico;

  const R20FormDialog({
    super.key,
    required this.folio,
    required this.telefono,
    required this.tecnico,
  });

  @override
  State<R20FormDialog> createState() => _R20FormDialogState();
}

class _R20FormDialogState extends State<R20FormDialog> {
  final _nombreController = TextEditingController();
  final _direccionController = TextEditingController();
  final _observacionesController = TextEditingController();

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text(
        'Datos para el R-20',
        style: TextStyle(color: Color(0xFF013B3D)),
      ),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: _nombreController,
              decoration: const InputDecoration(
                labelText: 'Nombre del Cliente',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _direccionController,
              decoration: const InputDecoration(
                labelText: 'Dirección Completa',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _observacionesController,
              maxLines: 2,
              decoration: const InputDecoration(
                labelText: 'Observaciones (Opcional)',
                border: OutlineInputBorder(),
              ),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancelar'),
        ),
        ElevatedButton(
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFF8BC34A),
          ),
          onPressed: () {
            if (_nombreController.text.isEmpty ||
                _direccionController.text.isEmpty) {
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Nombre y Dirección son obligatorios'),
                ),
              );
              return;
            }
            // Devolvemos los datos capturados
            Navigator.pop(context, {
              'nombre': _nombreController.text,
              'direccion': _direccionController.text,
              'observaciones': _observacionesController.text,
            });
          },
          child: const Text('Generar R-20'),
        ),
      ],
    );
  }
}
