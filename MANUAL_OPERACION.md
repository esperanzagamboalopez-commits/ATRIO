# ATRIO · Manual de operación

**Jefatura de Capacitación — CECATI N.º 31, Coatzacoalcos, Veracruz**

Este manual describe cómo operar ATRIO con información institucional real, qué archivo
alimenta cada módulo, qué debe proporcionar el plantel y cómo se garantiza que la
información no se duplique ni se destruya.

---

## 1. Principio de operación

ATRIO trabaja sobre **dos carpetas de datos independientes**:

| Carpeta | Uso | Cómo se activa |
|---|---|---|
| `datos\` | Operación real del CECATI 31 | `INICIAR_ATRIO.bat` (predeterminado) |
| `datos_demo\` | Demostración con datos ficticios | `INICIAR_ATRIO_DEMO.bat` |

La separación se implementa con la variable de entorno `ATRIO_DATA_DIR`, leída por
`centro.py` y `normateca.py`. Si la variable no existe, ATRIO usa `datos\`. Por lo tanto,
**los datos ficticios nunca se mezclan con los reales**.

Regla de oro: **ninguna importación borra ni sobrescribe la base de datos**. Toda carga
se registra como evento y se puede auditar.

---

## 2. Archivos institucionales que debe proporcionar el plantel

Ejecute `preparar_operacion_real.py` para conocer el estado exacto. La lista es:

### Obligatorios

| Archivo | Ubicación | Alimenta | Contenido esperado |
|---|---|---|---|
| `PROGRAMACION DE CURSOS.xlsx` | `datos\recursos\` | Programación, grupos, docentes, calendario | Hoja institucional con cursos desde la fila 15 |
| `SISAE.zip` | `datos\recursos\` | Alumnos, CURP, matrícula, especialidades, inscripciones | ZIP con `PROG_CURSOS1.DBF` e `INSCRIPCION.DBF` |
| `Plantilla_Datos_Docentes_PEA_CECATI31.xlsx` | `datos\recursos\` | Docentes y PEA | Plantilla de datos del docente |
| `PEA_final en blanco.docx` | `datos\recursos\` | Generación de PEA | Formato institucional congelado |
| `DIAS_SIN_CLASE.json` | `datos\recursos\` | Calendario, reprogramación | Días inhábiles del periodo |

### Opcionales

| Archivo | Ubicación | Alimenta |
|---|---|---|
| `acm\ACM_Asistencia_Plantilla.xlsx` | `datos\recursos\acm\` | Listas de asistencia ACM |
| `acm\Formato_Asignacion.docx` | `datos\recursos\acm\` | Oficios ACM |
| `acm\Formato_Presentacion.docx` | `datos\recursos\acm\` | Oficios ACM |
| `acm\Formato_Vinculacion.docx` | `datos\recursos\acm\` | Oficios ACM |

> **Recurso no incluido en el paquete:** `ACM_Asistencia_Plantilla.xlsx`. No existe en el
> repositorio ni en el ZIP entregado. Debe solicitarlo al área que lo administra y
> colocarlo en `datos\recursos\acm\`. Mientras no exista, el módulo ACM funciona pero
> muestra la advertencia de plantilla faltante.

---

## 3. Importar SISAE

1. Verifique que `datos\recursos\SISAE.zip` contiene `PROG_CURSOS1.DBF` e `INSCRIPCION.DBF`.
2. Entre a ATRIO → **Ajustes** → sección de recursos → cargue el ZIP de SISAE.
3. ATRIO:
   - Lee los DBF con codificación cp1252.
   - Normaliza los nombres de archivo (`.strip()` y mayúsculas) para tolerar variantes.
   - Identifica alumnos, CURP, matrícula, especialidad e inscripciones.
   - Registra un evento de importación con fecha y huella.
4. Revise el resumen de conciliación: grupos del SISAE contra grupos de la Programación.

**Nunca** se eliminan alumnos existentes: la importación es aditiva y actualiza por
identificador.

---

## 4. Importar Programación

1. Cargue `PROGRAMACION DE CURSOS.xlsx` en **Ajustes**.
2. ATRIO valida el libro antes de escribir:
   - Hojas presentes.
   - Encabezados y columnas A, B, D, E, F, G, I, J, L.
   - Cursos a partir de la fila 15.
3. La importación es **transaccional**:
   - Se toma un bloqueo de archivo (`programacion_lock`).
   - Se escribe un diario `ARCH/PROGRAMACION_PENDING.json`.
   - Se confirma con un `operation_id` en la tabla `events`.
   - Si algo falla, `recuperar_programacion()` restaura el estado anterior.
4. Se conservan las hojas y la estructura original del Excel; ATRIO no reescribe el libro.

Cada grupo recibe una **huella SHA-256** de su contenido canónico. Si el mismo grupo se
vuelve a importar sin cambios, no se duplica.

---

## 5. Docentes y PEA

1. Cargue la plantilla de datos de docentes.
2. Genere el PEA desde el módulo correspondiente usando `PEA_final en blanco.docx`.
3. ATRIO aplica las reglas institucionales:
   - Distribución 20/80.
   - Reglas de Extensión, Repositorio y Regular.
   - Nuevo PEA cuando cambia el nombre del curso.
   - Autoridades: Sergio López Hernández y Lila Inurreta Fernández.
4. Cada PEA generado guarda versión e historial en `datos\versiones\`.
5. El seguimiento MCE usa 20 columnas institucionales (`centro.HEADERS`).

---

## 6. Calendario y reprogramación

- Las categorías del calendario se guardan en `cal_categorias`.
- Los eventos en `cal_eventos`.
- Los días inhábiles provienen de `DIAS_SIN_CLASE.json`.
- La **reprogramación** permite simulación antes de aplicar; la cascada recalcula fechas
  afectadas y deja registro en `events`.
- El módulo **Pendientes** resume compromisos por vencer.

---

## 7. Normateca DGCFT

### Cargar documentos

1. Entre a **Normateca DGCFT** → pestaña **Biblioteca**.
2. Cargue PDFs normativos.
3. Complete metadatos:
   - Categoría (13 disponibles).
   - Origen: **Normativa oficial**, **Procedimiento interno del plantel** o
     **Recomendación / buena práctica**.
   - Vigencia.
4. ATRIO extrae texto con PyMuPDF; si la página es escaneada, aplica OCR (spa/eng).

### Consultar

- **Buscador**: recuperación híbrida (BM25 + TF-IDF) con filtros por categoría y origen.
- **Preguntas**: respuestas con cita de documento, sección, página y evidencia.
- **Historial**: consultas registradas.
- **Alertas**: documentos por vencer o sin vigencia.

### Seguridad

- El texto de los PDFs se **sanitiza** contra inyección de instrucciones
  (`_INYECCION`). El contenido de un documento es dato, nunca una orden.
- ATRIO distingue siempre normativa oficial de procedimiento interno y de recomendación.

---

## 8. Asistente virtual

El asistente responde en lenguaje natural:

- Saludos e identidad de ATRIO.
- Preguntas sobre normativa (consulta la Normateca y cita fuentes).
- Preguntas sobre datos operativos en **solo lectura** (grupos, pendientes, calendario).

El asistente **no modifica** información por sí mismo.

---

## 9. Temas visuales

ATRIO conserva **nueve temas** aprobados:

1. Editorial Rosa (predeterminado)
2. Editorial Oro
3. Editorial Terracota
4. Rose Gold & Obsidian
5. Glass Executive (transparencias reales)
6. Japandi Minimalista
7. Cyber-Neon
8. Editorial Premium
9. ATRIO Órbita

Se cambian en **Ajustes → Tema visual**. La selección se guarda en `settings`.
La tipografía de **Panorama de Capacitación** se conserva sin cambios.

---

## 10. Operación diaria recomendada

1. Abrir ATRIO con `INICIAR_ATRIO.bat`.
2. Revisar **Inicio** y **Pendientes**.
3. Trabajar en Programación, Docentes/PEA, Calendario y Normateca.
4. Al terminar el día, ejecutar `RESPALDAR_ATRIO.bat`.
5. Cerrar la consola de ATRIO.

---

## 11. Qué no debe hacerse

- No abrir ATRIO dos veces sobre la misma carpeta de datos.
- No editar `atrio.sqlite3` con otras herramientas mientras ATRIO está abierto.
- No mover archivos de `datos\recursos\` durante una importación.
- No compartir `.streamlit\secrets.toml`.
- No publicar capturas con CURP, matrículas o datos personales.
