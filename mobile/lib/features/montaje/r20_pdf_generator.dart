import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:printing/printing.dart';

import '../../data/models/user_info.dart';

class R20PdfGenerator {
  static Future<void> generarYMostrar({
    required UserInfo tecnico,
    required String folio,
    required String telefono,
    required String nombreCliente,
    required String direccion,
    required String observaciones,
    required List<Map<String, dynamic>> materialesUsados,
  }) async {
    final pdf = pw.Document();

    pw.Widget cell(
      String text, {
      bool bold = false,
      double fontSize = 7,
      pw.Alignment align = pw.Alignment.centerLeft,
    }) {
      return pw.Container(
        padding: const pw.EdgeInsets.all(2),
        alignment: align,
        child: pw.Text(
          text,
          style: pw.TextStyle(
            fontSize: fontSize,
            fontWeight: bold ? pw.FontWeight.bold : pw.FontWeight.normal,
          ),
        ),
      );
    }

    pdf.addPage(
      pw.Page(
        pageFormat: PdfPageFormat.a4,
        margin: const pw.EdgeInsets.all(15),
        build: (pw.Context context) {
          return pw.Column(
            crossAxisAlignment: pw.CrossAxisAlignment.start,
            children: [
              // --- ENCABEZADO ---
              pw.Row(
                mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
                children: [
                  pw.Text(
                    'infinitum',
                    style: pw.TextStyle(
                      fontSize: 24,
                      fontWeight: pw.FontWeight.bold,
                      color: PdfColors.blue800,
                    ),
                  ),
                  pw.Column(
                    crossAxisAlignment: pw.CrossAxisAlignment.end,
                    children: [
                      pw.Text(
                        'TELÉFONOS DE MÉXICO S.A. DE C.V.',
                        style: pw.TextStyle(
                          fontSize: 9,
                          fontWeight: pw.FontWeight.bold,
                        ),
                      ),
                      pw.Text(
                        'PLANTA EXTERIOR',
                        style: pw.TextStyle(fontSize: 8),
                      ),
                      pw.Text(
                        'FIBRA R-20',
                        style: pw.TextStyle(
                          fontSize: 10,
                          fontWeight: pw.FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              pw.SizedBox(height: 5),
              pw.Center(
                child: pw.Container(
                  width: double.infinity,
                  color: PdfColors.grey300,
                  padding: const pw.EdgeInsets.symmetric(vertical: 2),
                  alignment: pw.Alignment.center,
                  child: pw.Text(
                    'ORDEN DE SERVICIO',
                    style: pw.TextStyle(
                      fontSize: 9,
                      fontWeight: pw.FontWeight.bold,
                    ),
                  ),
                ),
              ),

              // --- BLOQUE 1: DATOS GENERALES ---
              pw.Table(
                border: pw.TableBorder.all(width: 0.5),
                children: [
                  pw.TableRow(
                    children: [
                      cell('TELÉFONO:', bold: true),
                      cell(telefono),
                      cell('ESTATUS:', bold: true),
                      cell(''),
                      cell('HORA DE LLEGADA:', bold: true),
                      cell(''),
                    ],
                  ),
                  pw.TableRow(
                    children: [
                      cell('TIPO O.S.:', bold: true),
                      cell('INSTALACIÓN'),
                      cell('PISA:', bold: true),
                      cell(''),
                      cell('FECHA:', bold: true),
                      cell(DateTime.now().toString().substring(0, 10)),
                    ],
                  ),
                  pw.TableRow(
                    children: [
                      cell('N° DE O.S.:', bold: true),
                      cell(folio),
                      cell('FOLIO TEC.:', bold: true),
                      cell(''),
                      cell(''),
                      cell(''),
                    ],
                  ),
                ],
              ),

              // --- BLOQUE 2: DATOS CLIENTE ---
              pw.Table(
                border: pw.TableBorder.all(width: 0.5),
                children: [
                  pw.TableRow(
                    children: [
                      pw.Container(
                        padding: const pw.EdgeInsets.all(2),
                        child: pw.Text(
                          'NOMBRE DEL CLIENTE: $nombreCliente',
                          style: pw.TextStyle(
                            fontSize: 8,
                            fontWeight: pw.FontWeight.bold,
                          ),
                        ),
                      ),
                    ],
                  ),
                  pw.TableRow(
                    children: [
                      pw.Container(
                        padding: const pw.EdgeInsets.all(2),
                        child: pw.Text(
                          'DIRECCIÓN: $direccion',
                          style: pw.TextStyle(fontSize: 8),
                        ),
                      ),
                    ],
                  ),
                  pw.TableRow(
                    children: [
                      pw.Container(
                        padding: const pw.EdgeInsets.all(2),
                        child: pw.Text(
                          'ENTRE CALLES: ',
                          style: pw.TextStyle(fontSize: 8),
                        ),
                      ),
                    ],
                  ),
                ],
              ),

              // --- BLOQUE 3: UBICACIÓN ---
              pw.Table(
                border: pw.TableBorder.all(width: 0.5),
                children: [
                  pw.TableRow(
                    children: [
                      cell('EDIFICIO:', bold: true),
                      cell(''),
                      cell('TERMINAL:', bold: true),
                      cell(''),
                      cell('DEPTO.:', bold: true),
                      cell(''),
                      cell('PORTALERA:', bold: true),
                      cell(''),
                    ],
                  ),
                ],
              ),

              // --- BLOQUE 4: MATERIALES Y LONGITUD ---
              pw.Container(
                width: double.infinity,
                color: PdfColors.grey300,
                padding: const pw.EdgeInsets.symmetric(vertical: 2),
                alignment: pw.Alignment.center,
                child: pw.Text(
                  'MATERIAL INSTALADO',
                  style: pw.TextStyle(
                    fontSize: 8,
                    fontWeight: pw.FontWeight.bold,
                  ),
                ),
              ),
              pw.Table(
                border: pw.TableBorder.all(width: 0.5),
                columnWidths: {
                  0: const pw.FlexColumnWidth(2),
                  1: const pw.FlexColumnWidth(1),
                  2: const pw.FlexColumnWidth(2),
                  3: const pw.FlexColumnWidth(1),
                },
                children: [
                  // Inyección dinámica de materiales
                  ...materialesUsados.map((m) {
                    return pw.TableRow(
                      children: [
                        cell(m['material'].toString(), fontSize: 8),
                        cell(
                          m['cantidad'].toString(),
                          fontSize: 8,
                          align: pw.Alignment.center,
                        ),
                        cell(
                          'S/N: ${m['numero_serie']?.toString() ?? 'N/A'}',
                          fontSize: 8,
                        ),
                        cell('', fontSize: 8),
                      ],
                    );
                  }),
                  // Filas vacías para mantener el cuadro
                  if (materialesUsados.length < 5)
                    ...List.generate(5 - materialesUsados.length, (index) {
                      return pw.TableRow(
                        children: [
                          cell('', fontSize: 8),
                          cell('', fontSize: 8),
                          cell('', fontSize: 8),
                          cell('', fontSize: 8),
                        ],
                      );
                    }),
                ],
              ),

              // --- BLOQUE 5: DATOS DE LA ONT ---
              pw.Container(
                width: double.infinity,
                color: PdfColors.grey300,
                padding: const pw.EdgeInsets.symmetric(vertical: 2),
                alignment: pw.Alignment.center,
                child: pw.Text(
                  'DATOS DE LA ONT INSTALADA',
                  style: pw.TextStyle(
                    fontSize: 8,
                    fontWeight: pw.FontWeight.bold,
                  ),
                ),
              ),
              pw.Table(
                border: pw.TableBorder.all(width: 0.5),
                children: [
                  pw.TableRow(
                    children: [
                      cell('NÚMERO DE SERIE:', bold: true),
                      cell(
                        materialesUsados.isNotEmpty
                            ? materialesUsados[0]['numero_serie'].toString()
                            : '',
                      ),
                      cell('HORA DE GENERACIÓN PORTAL:', bold: true),
                      cell(''),
                    ],
                  ),
                  pw.TableRow(
                    children: [
                      cell('ALFANUMÉRICO:', bold: true),
                      cell(''),
                      cell('HORA DE LIQUIDACIÓN:', bold: true),
                      cell(''),
                    ],
                  ),
                  pw.TableRow(
                    children: [
                      cell('KEY:', bold: true),
                      cell(''),
                      cell('NOMBRE Y FIRMA DEL TÉCNICO:', bold: true),
                      cell(tecnico.name),
                    ],
                  ),
                  pw.TableRow(
                    children: [
                      cell('N° MODEM DE COBRE:', bold: true),
                      cell(''),
                      cell(''),
                      cell(''),
                    ],
                  ),
                ],
              ),

              // --- BLOQUE 6: OBSERVACIONES Y ENCUESTA ---
              pw.Row(
                crossAxisAlignment: pw.CrossAxisAlignment.start,
                children: [
                  // Observaciones (CORREGIDO AQUÍ)
                  pw.Expanded(
                    flex: 1,
                    child: pw.Container(
                      height: 100,
                      decoration: pw.BoxDecoration(
                        border: pw.Border.all(width: 0.5),
                      ),
                      padding: const pw.EdgeInsets.all(3),
                      child: pw.Column(
                        crossAxisAlignment: pw.CrossAxisAlignment.start,
                        children: [
                          pw.Text(
                            'OBSERVACIONES:',
                            style: pw.TextStyle(
                              fontSize: 8,
                              fontWeight: pw.FontWeight.bold,
                            ),
                          ),
                          pw.SizedBox(height: 2),
                          pw.Text(
                            observaciones,
                            style: pw.TextStyle(fontSize: 8),
                          ),
                        ],
                      ),
                    ),
                  ),
                  // Encuesta (CORREGIDO AQUÍ)
                  pw.Expanded(
                    flex: 1,
                    child: pw.Container(
                      height: 100,
                      decoration: pw.BoxDecoration(
                        border: pw.Border.all(width: 0.5),
                      ),
                      padding: const pw.EdgeInsets.all(3),
                      child: pw.Column(
                        crossAxisAlignment: pw.CrossAxisAlignment.start,
                        children: [
                          pw.Text(
                            'Estimado cliente: ¿El técnico le ofreció productos Telmex?',
                            style: pw.TextStyle(
                              fontSize: 7,
                              fontWeight: pw.FontWeight.bold,
                            ),
                          ),
                          pw.SizedBox(height: 3),
                          _buildEncuestaRow(
                            '1) Incremento de velocidad (Cambio de paquete)',
                          ),
                          _buildEncuestaRow('2) Extensor de señal Wi-Fi'),
                          _buildEncuestaRow('3) Router'),
                          _buildEncuestaRow('4) Renta de Claro Player'),
                        ],
                      ),
                    ),
                  ),
                ],
              ),

              // --- BLOQUE 7: RECIBÍ DE CONFORMIDAD ---
              pw.Container(
                width: double.infinity,
                color: PdfColors.grey300,
                padding: const pw.EdgeInsets.symmetric(vertical: 2),
                alignment: pw.Alignment.center,
                child: pw.Text(
                  'RECIBÍ DE CONFORMIDAD (NOMBRE Y FIRMA)',
                  style: pw.TextStyle(
                    fontSize: 8,
                    fontWeight: pw.FontWeight.bold,
                  ),
                ),
              ),
              pw.SizedBox(height: 40),

              // --- FIRMAS ---
              pw.Row(
                mainAxisAlignment: pw.MainAxisAlignment.spaceAround,
                children: [
                  pw.Column(
                    children: [
                      pw.Container(
                        width: 150,
                        decoration: pw.BoxDecoration(
                          border: pw.Border(top: pw.BorderSide()),
                        ),
                      ),
                      pw.SizedBox(height: 3),
                      pw.Text(
                        'Firma del Cliente',
                        style: pw.TextStyle(fontSize: 8),
                      ),
                    ],
                  ),
                  pw.Column(
                    children: [
                      pw.Container(
                        width: 150,
                        decoration: pw.BoxDecoration(
                          border: pw.Border(top: pw.BorderSide()),
                        ),
                      ),
                      pw.SizedBox(height: 3),
                      pw.Text(
                        'Firma del Técnico',
                        style: pw.TextStyle(fontSize: 8),
                      ),
                    ],
                  ),
                ],
              ),

              pw.Spacer(),
              pw.Divider(thickness: 0.5),
              pw.Row(
                mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
                children: [
                  pw.Text(
                    'carso / Kb/TEL',
                    style: pw.TextStyle(
                      fontSize: 10,
                      fontWeight: pw.FontWeight.bold,
                      color: PdfColors.grey600,
                    ),
                  ),
                  pw.Text('FR-PE-58 Rev.02', style: pw.TextStyle(fontSize: 7)),
                ],
              ),
            ],
          );
        },
      ),
    );

    await Printing.layoutPdf(
      onLayout: (PdfPageFormat format) async => pdf.save(),
      name: 'R20_Fibra_$folio.pdf',
    );
  }

  // Helper para las preguntas de la encuesta
  static pw.Widget _buildEncuestaRow(String texto) {
    return pw.Padding(
      padding: const pw.EdgeInsets.only(bottom: 2),
      child: pw.Row(
        mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
        children: [
          pw.Expanded(
            child: pw.Text(texto, style: const pw.TextStyle(fontSize: 7)),
          ),
          pw.Row(
            children: [
              pw.Text('SI', style: const pw.TextStyle(fontSize: 7)),
              pw.SizedBox(width: 2),
              pw.Container(
                width: 7,
                height: 7,
                decoration: pw.BoxDecoration(border: pw.Border.all(width: 0.5)),
              ),
              pw.SizedBox(width: 5),
              pw.Text('NO', style: const pw.TextStyle(fontSize: 7)),
              pw.SizedBox(width: 2),
              pw.Container(
                width: 7,
                height: 7,
                decoration: pw.BoxDecoration(border: pw.Border.all(width: 0.5)),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
