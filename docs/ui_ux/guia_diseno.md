# LECE-APP — Guía de UI y UX

Criterios acordados para las interfaces futuras de Desktop y Mobile. La prioridad es una experiencia clara, coherente, accesible y rápida, sin comprometer la autorización empresarial.

## Identidad y jerarquía

- Mantener logotipo, identidad de LECE-APP y colores de marca cuando correspondan. Usar fondos neutros, superficies con contraste y acentos moderados. Adaptar colores al tema claro u oscuro del usuario.
- Separar el encabezado de identidad y contexto (empresa activa, usuario, rol, área) del área de acciones. Mostrar cada dato una sola vez. No sustituir nombres empresariales por textos fijos.
- Utilizar títulos claros, texto secundario legible y agrupaciones por tarea. Evitar bordes gruesos, decoraciones innecesarias y formularios saturados.
- Usar una escala de espaciado consistente: 4, 8, 12, 16, 20 y 24 píxeles lógicos. En Desktop, controles principales de aproximadamente 40–44 píxeles de altura; adaptar a las necesidades de cada formulario y al escalado del sistema.
- Mantener tarjetas y formularios con márgenes y alineaciones uniformes. Ajustar columnas a la anchura disponible; evitar tamaños rígidos que corten textos. Permitir desplazamiento vertical cuando sea necesario.

## Interacción y rendimiento

- Preferir controles nativos que respondan inmediatamente. Por ejemplo, mostrar catálogos autorizados de la sesión en un ComboBox sin consultar la API al abrirlo.
- Ejecutar las operaciones HTTP potencialmente lentas fuera del hilo gráfico. En PyQt6, usar QThread/señales u otro mecanismo apropiado; no manipular widgets desde el trabajador. En Flutter, usar operaciones asíncronas y estados de carga.
- Mostrar qué operación se está realizando, evitar clics duplicados y deshabilitar solo las acciones incompatibles con ella. Mantener la interfaz responsiva, sin prometer tiempos de red que no se han medido.
- Diferenciar carga, resultado vacío, error, éxito y falta de autorización. Dar mensajes de error útiles sin exponer tokens, contraseñas ni excepciones internas.
- Conservar el estado anterior si una operación no se confirma. Mostrar una nueva empresa activa únicamente cuando el backend autorice el cambio; no inferir permisos a partir de la UI.

## Accesibilidad y consistencia

- Etiquetas claras, nombres accesibles, orden lógico de tabulación y foco de teclado visible. No depender exclusivamente del color para comunicar estado.
- Controles interactivos con estados normal, hover, focus, pressed y disabled según corresponda. Si no hay alternativas, mostrar un valor estático en lugar de simular una acción.
- Texto de interfaz en español, con términos consistentes: empresa activa, área, COPE, rol, personal, guardar y cerrar sesión.
- En tablas de gestión: búsqueda y filtros comprensibles, encabezados legibles, columnas ajustables según el contenido y retroalimentación de carga. Distinguir acciones destructivas de las habituales.
- En Mobile, adaptar navegación, densidad y áreas táctiles al dispositivo; no copiar literalmente una ventana de escritorio.

## Validación por entrega

- Revisar visualmente tema claro/oscuro, ventanas estrechas, nombres largos, diferentes roles y estados de espera/error.
- Confirmar que las acciones y señales siguen conectadas. Si solo se modifica la presentación, evitar repetir todas las pruebas de negocio; hacer una comprobación visual y de la interacción afectada.
- Actualizar el documento del módulo y registrar limitaciones reales de la validación. No dar por probada una UI que no se ha ejecutado.

Esta guía es una base evolutiva; no introduce dependencias ni sustituye los controles de seguridad del backend.
