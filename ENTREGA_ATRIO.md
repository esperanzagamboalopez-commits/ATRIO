# ENTREGA DEFINITIVA DE ATRIO

**Jefatura de Capacitación — CECATI N.º 31, Coatzacoalcos, Veracruz**

**Fecha de entrega:** 2026-11-10
**Versión del paquete:** ATRIO 1.0 · entrega Windows / operación real
**Estado global:** código completo, instalable y probado. Los datos institucionales reales los aporta la Jefatura.

---

## 0. Corrección importante sobre los datos

En la entrega anterior la carpeta `datos\recursos\` todavía contenía los archivos de **demostración** (una programación con cuatro docentes ficticios y nueve cursos de ejemplo, además de un SISAE de prueba). Por eso ATRIO mostraba datos de demo aunque se abriera con `INICIAR_ATRIO.bat`.

Eso ya está corregido en este paquete:

- `datos\recursos\` **ya no contiene** `PROGRAMACION DE CURSOS.xlsx` ni `SISAE.zip` de demostración.
- `datos\recursos\Plantilla_Datos_Docentes_PEA_CECATI31.xlsx` quedó **vacía, solo con encabezados** (sin docentes ficticios).
- `datos\atrio.sqlite3` de demostración se movió a `datos_demo\`; la carpeta `datos\` arranca con **0 grupos**.
- Todo lo de demostración vive ahora en `datos_demo\`, que solo usa `INICIAR_ATRIO_DEMO.bat`.
- ATRIO muestra en **Ajustes** y en **Respaldos** una etiqueta que dice `MODO OPERACIÓN REAL` o `MODO DEMOSTRACIÓN · datos ficticios`, con la carpeta de datos activa y el número de grupos cargados.

El procedimiento para cargar los datos reales está en `GUIA_DATOS_REALES.md`.

### 0.1 Corrección de la carga y actualización de la Programación

También se corrigió un bloqueo que impedía la primera carga real: ATRIO exigía un respaldo
anterior y se detenía con *«No existe una programación anterior para respaldar»* cuando
todavía no había ningún Excel. Ahora:

- La **primera carga** se permite sin respaldo previo; el journal registra `primera_carga`.
  Si la operación se interrumpe, el Excel parcial se retira y no queda una programación a medias.
- La **actualización posterior** conserva respaldo en `datos\versiones\` y refresca los grupos
  al instante.
- Si se **copia** un Excel nuevo en `datos\recursos\` y se reinicia, ATRIO compara la huella
  SHA-256 con la última importada y **reimporta automáticamente**; ya no hace falta borrar la base.
- La interfaz confirma con *«Programación actualizada: N grupos vigentes»* y muestra los avisos
  de conciliación.

Se añadieron dos pruebas de regresión (primera carga sin versión previa y recuperación de una
primera carga interrumpida): la suite pasa de 125 a **127 pruebas**.

---

## 1. Entregables

| Entregable | Archivo | Estado |
|---|---|---|
| Código fuente completo (22 módulos) | `app.py` + módulos `.py` | ✅ Incluido |
| Interfaz y 9 temas visuales | `tema.py`, `interfaz.py`, `hoja*.html` | ✅ Incluido |
| Componente de hojas | `puente/`, `hojas.py` | ✅ Incluido |
| Base de datos y capa de datos | `centro.py` | ✅ Incluido |
| Normateca DGCFT (RAG) | `normateca.py`, `normateca_ui.py` | ✅ Incluido |
| Asistente virtual | `asistente_atrio_101214.py` | ✅ Incluido |
| Pruebas automáticas | `tests/` (127 pruebas) | ✅ Incluido |
| Scripts de Windows | `INSTALAR_ATRIO.bat`, `INICIAR_ATRIO.bat`, `INICIAR_ATRIO_DEMO.bat`, `RESPALDAR_ATRIO.bat`, `ACTUALIZAR_ATRIO.bat` | ✅ Incluido |
| Preparación de operación real | `preparar_operacion_real.py` | ✅ Incluido |
| Verificación de instalación | `verificar_instalacion.py` | ✅ Incluido |
| Generador de datos demo | `herramientas/generar_datos_demo.py` | ✅ Incluido |
| Manuales | `MANUAL_INSTALACION.md`, `MANUAL_OPERACION.md`, `MANUAL_MANTENIMIENTO.md` | ✅ Incluido |
| Guía demo → datos reales | `GUIA_DATOS_REALES.md` | ✅ Incluido |
| Inventarios | `INVENTARIO_MODULOS.md`, `INVENTARIO_ARCHIVOS.txt` | ✅ Incluido |
| Dependencias fijadas | `requirements.txt`, `requirements-dev.txt` | ✅ Incluido |

---

## 2. Pruebas de entrega (ejecución real)

| # | Prueba | Resultado |
|---|---|---|
| 1 | `pytest` suite completa | **127 passed** |
| 2 | Importación de los 43 módulos | **43 / 43 OK** |
| 3 | Arranque de Streamlit (HTTP) | **200 OK** |
| 4 | Lectura de SISAE (DBF) | 9 registros de cursos + 89 de inscripción |
| 5 | Importación de Programación | `(9, [])` → 9 grupos |
| 6 | Integridad SQLite | `PRAGMA integrity_check` → `ok` |
| 7 | Reimportación sin duplicar | 9 → 9 grupos |
| 8 | Respaldo ZIP | 1,254,584 B · 9 archivos · restaura 9 grupos + 12 eventos |
| 9 | `preparar_operacion_real.py` | Detecta correctamente los archivos faltantes |
| 10 | Extracción limpia del ZIP + `pytest` | **127 passed** |

---

## 3. Módulos (22) y archivo principal

| Módulo | Archivo principal | Estado |
|---|---|---|
| Inicio | `tablero_inicio.py` | ✅ |
| Programación | `centro.py` | ✅ |
| Mi Calendario | `calendario.py` | ✅ |
| Pendientes | `pendientes.py`, `motor_pendientes.py` | ✅ |
| Reprogramación | `reprogramacion.py` | ✅ |
| Adaptar PDF | `adaptar_pdf.py` | ✅ |
| Acciones Móviles | `trabajos.py` | ✅ |
| Preparar PEA | `pea_wizard_112.py`, `flujo_pea_111.py` | ✅ |
| PEA históricos | `pea_historicos_101212.py` | ✅ |
| Seguimiento y MCE | `revision_pea_111.py` | ✅ |
| Control escolar | `credenciales.py` | ✅ |
| Constancias y folios | `salida.py` | ✅ |
| Excel para MCE | `pea_excel.py` | ✅ |
| Mis PEA | `pea_repositorio_actual_101213.py` | ✅ |
| SISAE · Cortes | `cortes.py`, `evaluacion_sisae.py` | ✅ |
| Auditoría histórica | `modulo_auditoria_sisae.py` | ✅ |
| Evaluación trimestral | `evaluacion_sisae.py` | ✅ |
| Revisor | `revisor_pea_112.py` | ✅ |
| Asistente virtual | `asistente_atrio_101214.py` | ✅ |
| Normateca DGCFT | `normateca.py`, `normateca_ui.py` | ✅ |
| Ajustes | `orden_menu.py` + bloque en `app.py` | ✅ |
| Respaldos | `centro.backup()` + bloque en `app.py` | ✅ |

---

## 4. Recursos institucionales requeridos

| Recurso | ¿Incluido? | Dónde va |
|---|---|---|
| `PROGRAMACION DE CURSOS.xlsx` | ❌ No incluido (evita datos demo) | `datos\recursos\` |
| `SISAE.zip` (o carpeta SISAE) | ❌ No incluido (evita datos demo) | `datos\recursos\` |
| `Plantilla_Datos_Docentes_PEA_CECATI31.xlsx` | ⚠️ Incluida vacía (solo encabezados) | `datos\recursos\` |
| `PEA_final en blanco.docx` | ✅ Incluido | `datos\recursos\` |
| `DIAS_SIN_CLASE.json` | ✅ Incluido (editable) | `datos\recursos\` |
| `MEMBRETE.docx` | ❌ Debe aportarlo la Jefatura | `datos\recursos\` |
| `CALENDARIO.pdf` | ❌ Debe aportarlo la Jefatura | `datos\recursos\` |
| Formatos ACM (Asignación, Presentación, Vinculación) | ✅ Incluidos | `datos\recursos\acm\` |
| `ACM_Asistencia_Plantilla.xlsx` | ❌ **No se incluye** — debe colocarse en `datos\recursos\acm\` | `datos\recursos\acm\` |

> **Declaración expresa:** el único recurso que ATRIO no puede generar ni inventar es `ACM_Asistencia_Plantilla.xlsx`. Debe copiarse manualmente en `datos\recursos\acm\`. El resto de archivos institucionales los aporta la Jefatura en `datos\recursos\`.

---

## 5. Limitaciones conocidas

- Los datos institucionales reales no se incluyen por diseño (privacidad y para evitar mezclar demo con operación).
- `ACM_Asistencia_Plantilla.xlsx` debe aportarse manualmente.
- La generación de respuestas del Asistente con modelo de lenguaje es opcional (`google-genai`); sin clave funciona en modo local por reglas.
- La Normateca requiere que la Jefatura cargue los PDF oficiales; el motor RAG (FTS5 + BM25 + coseno) ya está implementado.

---

## 6. Separación demo / operación real

| Modo | Script | Carpeta de datos | Puerto |
|---|---|---|---|
| Operación real | `INICIAR_ATRIO.bat` | `datos\` | 8501 |
| Demostración | `INICIAR_ATRIO_DEMO.bat` | `datos_demo\` | 8502 |

Nunca se mezclan: cada modo usa su propia carpeta, su propia base `atrio.sqlite3` y su propia Normateca. Cambiar de modo no borra ni sobrescribe nada.

---

## 7. Seguridad e integridad

- Rutas relativas (`ROOT = Path(__file__).resolve().parent`) → funciona en Windows 10/11.
- SQLite local con `PRAGMA synchronous=FULL` y WAL en Normateca.
- Importación transaccional de Programación con journal y recuperación ante corte.
- Huellas SHA-256 de grupos para impedir duplicados.
- Respaldos ZIP verificables y restaurables.
- Saneamiento anti-inyección de texto extraído de PDF en la Normateca.

---

## 8. Instalación rápida

1. Descomprimir el ZIP en una carpeta local (por ejemplo `C:\ATRIO`).
2. Doble clic en `INSTALAR_ATRIO.bat` (crea `.venv` e instala dependencias).
3. Doble clic en `verificar_instalacion.py` o ejecutar `verificar_instalacion.py` para comprobar el entorno.
4. Para operar con datos reales: ejecutar `preparar_operacion_real.py` y colocar los archivos en `datos\recursos\`.
5. Doble clic en `INICIAR_ATRIO.bat`.

Detalle completo en `MANUAL_INSTALACION.md`.

---

## 9. Contenido del ZIP

Código fuente, interfaz, temas, pruebas, scripts `.bat`, manuales, guías, inventarios y recursos base (plantilla PEA en blanco, días inhábiles, formatos ACM). Se excluyen: bases de datos de trabajo, salidas generadas, versiones, `datos_demo\`, cachés y entornos virtuales.
