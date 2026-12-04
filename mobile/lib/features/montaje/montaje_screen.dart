import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/network/api_client.dart';
import '../../data/models/user_info.dart';

class MontajeScreen extends StatefulWidget {
  final UserInfo userInfo;
  const MontajeScreen({super.key, required this.userInfo});

  @override
  State<MontajeScreen> createState() => _MontajeScreenState();
}

class _MontajeScreenState extends State<MontajeScreen> {
  bool _isLoading = true;
  List<dynamic> _folios = [];

  @override
  void initState() {
    super.initState();
    _cargarFolios();
  }

  Future<void> _cargarFolios() async {
    try {
      final response = await ApiClient.instance.get(
        '/montaje/folios',
        queryParameters: {
          'area': widget.userInfo.areaName,
          'cope': widget.userInfo.cope,
          'exp_tecnico': widget.userInfo.name,
        },
      );
      setState(() {
        _folios = response.data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Error al cargar folios: $e')));
    }
  }

  // --- NUEVA FUNCIÓN PARA ABRIR EL MODAL ---
  Future<void> _abrirModalCuadre(dynamic folioData) async {
    final result = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (context) => CuadreMaterialesDialog(
        userInfo: widget.userInfo,
        folioData: folioData,
      ),
    );

    if (result == true) {
      _cargarFolios();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Cuadre de Materiales'),
        backgroundColor: const Color(0xFF013B3D),
        foregroundColor: Colors.white,
        actions: [
          // Agregamos un botón para recargar manualmente por si acaso
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: () {
              setState(() => _isLoading = true);
              _cargarFolios();
            },
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _folios.isEmpty
          ? const Center(child: Text('No tienes folios pendientes de cuadre.'))
          : ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: _folios.length,
              itemBuilder: (context, index) {
                final folio = _folios[index];
                return Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: const BorderSide(color: Color(0xFFE6ECEB)),
                  ),
                  child: ListTile(
                    leading: const Icon(
                      Icons.assignment,
                      color: Color(0xFF013B3D),
                    ),
                    title: Text(
                      'Folio: ${folio['folio']}',
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    subtitle: Text(
                      'Tecnología: ${folio['tabla'].toString().replaceAll('_', ' ').toUpperCase()}',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => _abrirModalCuadre(folio),
                  ),
                );
              },
            ),
    );
  }
}

class CuadreMaterialesDialog extends StatefulWidget {
  final UserInfo userInfo;
  final dynamic folioData;

  const CuadreMaterialesDialog({
    super.key,
    required this.userInfo,
    required this.folioData,
  });

  @override
  State<CuadreMaterialesDialog> createState() => _CuadreMaterialesDialogState();
}

class _CuadreMaterialesDialogState extends State<CuadreMaterialesDialog> {
  bool _isLoading = true;
  bool _isSaving = false;
  bool _hasErrors = false; // <-- Control de errores global
  List<dynamic> _materiales = [];
  final Map<int, TextEditingController> _consumoControllers = {};

  @override
  void initState() {
    super.initState();
    _cargarMateriales();
  }

  @override
  void dispose() {
    for (var controller in _consumoControllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _cargarMateriales() async {
    try {
      final tabla = widget.folioData['tabla'];
      final folio = widget.folioData['folio'];

      final response = await ApiClient.instance.get(
        '/montaje/materiales/$tabla/$folio',
        queryParameters: {
          'area': widget.userInfo.areaName,
          'cope': widget.userInfo.cope,
          'exp_tecnico': widget.userInfo.name,
        },
      );

      final List<dynamic> data = response.data;
      for (var item in data) {
        final controller = TextEditingController(text: '0');
        // Conectar el controlador a la validación
        controller.addListener(_validarCantidades);
        _consumoControllers[data.indexOf(item)] = controller;
      }

      setState(() {
        _materiales = data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Error al cargar materiales: $e')));
    }
  }

  // --- NUEVA LÓGICA DE VALIDACIÓN ---
  void _validarCantidades() {
    bool error = false;
    for (int i = 0; i < _materiales.length; i++) {
      final asignado = int.tryParse(_materiales[i]['asignado'].toString()) ?? 0;
      final consumo = int.tryParse(_consumoControllers[i]?.text ?? '0') ?? 0;

      if (consumo < 0 || consumo > asignado) {
        error = true;
      }
    }
    if (_hasErrors != error) {
      setState(() => _hasErrors = error);
    }
  }

  Future<void> _guardarCuadre() async {
    if (_hasErrors) return;

    setState(() => _isSaving = true);

    try {
      final List<Map<String, dynamic>> consumos = [];
      for (int i = 0; i < _materiales.length; i++) {
        final cant = int.tryParse(_consumoControllers[i]?.text ?? '0') ?? 0;
        if (cant > 0) {
          consumos.add({
            "tipo": _materiales[i]['tipo'],
            "numero_serie": _materiales[i]['numero_serie'],
            "descripcion": _materiales[i]['material'],
            "cantidad": cant,
          });
        }
      }

      if (consumos.isEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Ingrese al menos un consumo')),
        );
        setState(() => _isSaving = false);
        return;
      }

      final payload = {
        "tabla_origen": widget.folioData['tabla'],
        "folio": widget.folioData['folio'],
        "area": widget.userInfo.areaName,
        "cope": widget.userInfo.cope,
        "exp_tecnico": widget.userInfo.name,
        "consumos": consumos,
      };

      // Enviar a la API para descontar el material
      await ApiClient.instance.post('/montaje/guardar', data: payload);

      if (!mounted) return;

      // Cerrar el modal de cuadre de materiales
      Navigator.pop(context, true);

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Cuadre guardado correctamente'),
          backgroundColor: Colors.green,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Error al guardar cuadre: $e'),
          backgroundColor: Colors.red,
        ),
      );
    } finally {
      if (mounted) setState(() => _isSaving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(
        'Cuadre: ${widget.folioData['folio']}',
        style: const TextStyle(color: Color(0xFF013B3D)),
      ),
      content: _isLoading
          ? const SizedBox(
              height: 100,
              child: Center(child: CircularProgressIndicator()),
            )
          : SizedBox(
              width: double.maxFinite,
              child: _materiales.isEmpty
                  ? const Text('No hay materiales en custodia para este folio.')
                  : ListView.builder(
                      shrinkWrap: true,
                      itemCount: _materiales.length,
                      itemBuilder: (context, index) {
                        final item = _materiales[index];
                        final isMisc = item['tipo'] == 'Misceláneo';

                        final asignado =
                            int.tryParse(item['asignado'].toString()) ?? 0;
                        final consumo =
                            int.tryParse(
                              _consumoControllers[index]?.text ?? '0',
                            ) ??
                            0;
                        final hasErrorRow = consumo > asignado || consumo < 0;

                        return Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Row(
                            children: [
                              Icon(
                                isMisc ? Icons.cable : Icons.router,
                                color: const Color(0xFF013B3D),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      item['material'] ?? 'Sin descripción',
                                      style: const TextStyle(
                                        fontWeight: FontWeight.bold,
                                      ),
                                    ),
                                    Text(
                                      'Asignado: $asignado | Serie: ${item['numero_serie'] ?? 'N/A'}',
                                      style: TextStyle(
                                        fontSize: 12,
                                        color: hasErrorRow
                                            ? Colors.red
                                            : Colors.grey,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              SizedBox(
                                width: 80,
                                child: TextField(
                                  controller: _consumoControllers[index],
                                  keyboardType: TextInputType.number,
                                  inputFormatters: [
                                    FilteringTextInputFormatter.digitsOnly,
                                  ], // Solo números
                                  decoration: InputDecoration(
                                    labelText: 'Cant.',
                                    border: const OutlineInputBorder(),
                                    errorText: hasErrorRow
                                        ? 'Excede'
                                        : null, // Muestra error bajo el campo
                                  ),
                                ),
                              ),
                            ],
                          ),
                        );
                      },
                    ),
            ),
      actions: [
        TextButton(
          onPressed: _isSaving ? null : () => Navigator.pop(context, false),
          child: const Text('Cancelar'),
        ),
        ElevatedButton(
          // Deshabilitar si hay errores
          onPressed: (_isSaving || _hasErrors) ? null : _guardarCuadre,
          style: ElevatedButton.styleFrom(
            backgroundColor: _hasErrors ? Colors.grey : const Color(0xFF8BC34A),
          ),
          child: _isSaving
              ? const SizedBox(
                  height: 20,
                  width: 20,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: Colors.white,
                  ),
                )
              : const Text('Guardar Cuadre'),
        ),
      ],
    );
  }
}
