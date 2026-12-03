# ATRIO · Inventario de módulos y archivos

Este documento indica **qué archivo contiene la lógica de cada módulo** y **dónde están sus estilos**.
Todos los archivos viven en la raíz del proyecto salvo los indicados en subcarpetas.

## Núcleo y datos

| Componente | Archivo | Función |
|---|---|---|
| Punto de entrada | `app.py` | Arranque, menú, despacho de módulos, sesión, búsqueda global |
| Núcleo de datos | `centro.py` | SQLite, importación de Programación, lectura SISAE/DBF, estados, respaldos, recursos |
| Bloqueos | `bloqueos.py` | Bloqueo de archivo entre procesos (evita corrupción al escribir Excel) |
| Identidad de grupos | `identidad_programacion.py` | Huellas SHA-256, conciliación de grupos, grupos operativos |
| Acceso | `acceso.py` | Contraseña privada (secrets/env), sin clave por defecto |
| Trabajos | `trabajos.py` | Tareas de fondo / utilidades |
| Validaciones | `validaciones_1013.py` | Reglas de validación compartidas |
| Núcleo IA | `nucleo_atrio_101215.py` | Orquestación del asistente |
| Consultas IA | `atrio_consultas_1012141.py` | Consultas verificadas sobre datos |

## Interfaz y tema

| Componente | Archivo | Función |
|---|---|---|
| Interfaz / CSS global | `interfaz.py` | Tema, menú lateral con iconos, encabezados, tarjetas, capas Glass |
| Catálogo de temas | `tema.py` | 9 temas, tokens de color, CSS raíz, Órbita |
| Orden del menú / Ajustes | `orden_menu.py` | Reordenar menú, panel de Ajustes |
| Laboratorio visual | `laboratorio_temas.html` | Referencia de los temas (HTML autónomo) |
| Laboratorio Órbita | `laboratorio_orbita_streamlit.py` | Editor de paleta Órbita |
| Estilos de Programación | `hoja2.html` | Interfaz de Programación (iframe) |
| Estilos de Preparar PEA | `hoja3.html` | Asistente PEA (iframe) |
| Estilos de Control escolar | `hoja4.html` | Control escolar / credenciales (iframe) |
| Estilos de Constancias | `hoja5.html` | Constancias y folios (iframe) |
| Estilos de Inicio | `inicio.html` | Portada / bienvenida |
| Puente del componente | `puente/index.html` | Contenedor iframe del componente `atrio_hoja` |

## Módulos funcionales (menú)

| Módulo del menú | Archivo principal | Estado |
|---|---|---|
| Inicio | `tablero_inicio.py` + `inicio.html` | Funcional |
| Programación | `hojas.py` (`show(2,…)`) + `hoja2.html` | Funcional |
| Mi Calendario | `calendario.py` | Funcional |
| Pendientes | `pendientes.py` + `motor_pendientes.py` | Funcional |
| Reprogramación | `reprogramacion.py` | Funcional |
| Adaptar PDF | `adaptar_pdf.py` | Funcional |
| Acciones Móviles | `acm_oficios.py` + `acm_asistencia.py` | Funcional (listas requieren plantilla) |
| Preparar PEA | `hojas.py` (`show(3,…)`) + `pea_wizard_112.py` + `flujo_pea_111.py` | Funcional |
| PEA históricos | `pea_historicos_101212.py` | Funcional |
| Seguimiento y MCE | `hojas.py` (`show(3,…)` tracking) + `revisor_pea_112.py` | Funcional |
| Control escolar | `hojas.py` (`show(4,…)`) + `credenciales.py` | Funcional |
| Constancias y folios | `hojas.py` (`show(5,…)`) | Funcional |
| Excel para MCE | `salida.py` + `pea_excel.py` | Funcional |
| Mis PEA | `pea_biblioteca_109.py` | Funcional |
| SISAE · Cortes | `cortes.py` + `centro.sisae_bytes` | Funcional |
| Auditoría histórica | `modulo_auditoria_sisae.py` | Funcional |
| Evaluación trimestral | `evaluacion_sisae.py` | Funcional |
| Revisor | `revisor_pea_112.py` | Funcional |
| Asistente virtual | `asistente_atrio_101214.py` + `asistente_flotante.py` | Funcional |
| Normateca DGCFT | `normateca.py` + `normateca_ui.py` | Funcional |
| Ajustes | `orden_menu.py` + `app.py` (bloque Ajustes) | Funcional |
| Respaldos | `centro.backup()` + bloque en `app.py` | Funcional |

## Motor de documentos

| Componente | Archivo | Función |
|---|---|---|
| Generador PEA Extensión | `motor/generador_pea_extension_v6_4.py` | Genera PEA sobre la plantilla congelada |
| Control de calidad PEA | `motor/control_calidad_pea_v7.py` | Valida 20% teórico / 80% práctico, estructura |
| PEA PDF / FIEL | `pea_pdf_101212.py`, `pea_pdf_fiel_1012123.py` | Exportación y firma |
| PEA repositorio | `pea_repositorio_actual_101213.py` | Adaptación de PEA existente |
| Adaptación | `pea_adaptacion_1010.py` | Reglas de adaptación |
| Revisión | `revision_pea_111.py` | Flujo de revisión |
| Credenciales | `credenciales.py` | PowerPoint y relación Excel de firmas |
| Oficios ACM | `acm_oficios.py`, `acm_editor_10128.py`, `acm_tablas_10126.py` | Asignación, Presentación, Vinculación |
| Listas de asistencia | `acm_asistencia.py` | Requiere `ACM_Asistencia_Plantilla.xlsx` |

## Normateca (RAG local)

| Componente | Archivo | Función |
|---|---|---|
| Motor RAG | `normateca.py` | Ingesta, OCR, FTS5 + TF-IDF, vigencia, anti-inyección |
| Interfaz | `normateca_ui.py` | Biblioteca, Buscador, Preguntas, Historial, Alertas, Visor |

## Pruebas

| Archivo | Cobertura |
|---|---|
| `tests/` (13 archivos) | 125 pruebas: operación, identidad, grupos, reprogramación, calendario, pendientes, credenciales, temas, importación |
| `test_manual.py`, `test_cascada_v2.py` | Pruebas manuales de cascada |

## Scripts de Windows y utilidades

| Archivo | Función |
|---|---|
| `INSTALAR_ATRIO.bat` | Crea entorno, instala dependencias, configura contraseña |
| `INICIAR_ATRIO.bat` | Inicia ATRIO con datos reales |
| `INICIAR_ATRIO_DEMO.bat` | Inicia con datos ficticios aislados (`datos_demo/`) |
| `RESPALDAR_ATRIO.bat` | Genera ZIP de respaldo fechado |
| `ACTUALIZAR_ATRIO.bat` | Respalda y actualiza dependencias |
| `verificar_instalacion.py` | Diagnóstico completo |
| `preparar_operacion_real.py` | Prepara estructura de datos reales |
| `herramientas/generar_datos_demo.py` | Genera datos ficticios aislados |
