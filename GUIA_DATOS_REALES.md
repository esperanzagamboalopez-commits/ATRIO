# ATRIO · Cómo pasar del demo a TUS datos reales

**CECATI N.º 31 · Jefatura de Capacitación**

Esta guía responde exactamente a: *"¿cómo cambio del demo a mi base real y cómo hago que
se vean mis datos y no el demo?"*

---

## 1. Por qué se veían datos de demostración

ATRIO tiene **dos carpetas de datos independientes**:

| Carpeta | Qué contiene | Cómo se abre |
|---|---|---|
| `datos_demo\` | 9 grupos y 89 inscripciones **ficticias** | `INICIAR_ATRIO_DEMO.bat` (puerto 8502) |
| `datos\` | **Tus datos reales** del plantel | `INICIAR_ATRIO.bat` (puerto 8501) |

El paquete anterior incluía, dentro de `datos\recursos\`, un Excel de programación y un
SISAE **de prueba** con docentes ficticios. Como ATRIO importa automáticamente la
programación cuando la base está vacía, al abrir el modo real aparecían esos 9 grupos de
demostración.

**Ya está corregido:** la carpeta `datos\recursos\` del paquete entregado **no contiene
ningún dato ficticio**. Solo conserva formatos institucionales en blanco:

- `PEA_final en blanco.docx` (formato congelado)
- `Plantilla_Datos_Docentes_PEA_CECATI31.xlsx` (**vacía**, solo encabezados)
- `DIAS_SIN_CLASE.json` (ejemplo; sustitúyelo por el real)
- `acm\Formato_Asignacion.docx`, `Formato_Presentacion.docx`, `Formato_Vinculacion.docx`
- `LEEME_RECURSOS.txt` (instrucciones dentro de la carpeta)

---

## 2. Cómo saber en qué modo estás (sin adivinar)

Abre **Ajustes**. Arriba verás una línea como:

```text
MODO OPERACIÓN REAL · Carpeta: C:\ATRIO\datos · Base: creada · Grupos: 12
```

o bien:

```text
MODO DEMOSTRACIÓN · datos ficticios · Carpeta: C:\ATRIO\datos_demo · Base: creada · Grupos: 9
```

La misma etiqueta aparece en **Respaldos**. Si dice DEMOSTRACIÓN, estás viendo datos
ficticios. Si dice OPERACIÓN REAL y "Grupos: 0", todavía no has cargado tu programación.

---

## 3. Procedimiento para cargar TUS datos (3 pasos)

### Paso 1 · Preparar la carpeta real

Abre una consola en `C:\ATRIO` y ejecuta:

```bat
.venv\Scripts\python.exe preparar_operacion_real.py
```

Crea `datos\recursos\`, `datos\salidas\`, `datos\versiones\` y te dice **qué archivos
faltan**. Nunca borra ni sobrescribe una base existente.

### Paso 2 · Colocar tus archivos institucionales

Dos formas, ambas válidas:

**A) Desde ATRIO (recomendada).** Entra a **Ajustes → "Recursos · archivos y plantillas
con respaldo"**, elige el recurso, sube tu archivo y pulsa **"Validar y guardar recurso"**.
ATRIO conserva la versión anterior como respaldo.

**B) Copiando archivos.** Colócalos en `C:\ATRIO\datos\recursos\` con el nombre exacto:

| Archivo | Nombre exacto requerido |
|---|---|
| Programación institucional | `PROGRAMACION DE CURSOS.xlsx` |
| Corte SISAE (ZIP con DBF) | `SISAE.zip` |
| Padrón de docentes | `Plantilla_Datos_Docentes_PEA_CECATI31.xlsx` |
| Plantilla PEA | `PEA_final en blanco.docx` |
| Días inhábiles | `DIAS_SIN_CLASE.json` |
| Listas ACM (opcional) | `acm\ACM_Asistencia_Plantilla.xlsx` |

> `ACM_Asistencia_Plantilla.xlsx` **no viene en el paquete** porque no existe en el origen.
> Solicítala al área que la administra. Mientras falte, el módulo ACM avisa pero funciona.

### Paso 3 · Importar y verificar

1. Abre ATRIO con **`INICIAR_ATRIO.bat`**.
2. Ve a **Ajustes → Recursos** y sube tu `PROGRAMACION DE CURSOS.xlsx`
   (o reinicia ATRIO: si la base está vacía, la importa sola).
3. Ve a **SISAE · Cortes** y sube tu `SISAE.zip`.
4. Entra a **Programación**: deben aparecer **tus** grupos, no los 9 de prueba.
5. Confirma en **Ajustes** que dice `MODO OPERACIÓN REAL` y que el número de grupos
   coincide con tu programación.

---

## 4. Si ya tienes una base real de antes (`atrio.sqlite3`)

Si conservas la base de una instalación anterior:

1. Ejecuta **`RESPALDAR_ATRIO.bat`** (por si acaso).
2. Copia tu `atrio.sqlite3` a `C:\ATRIO\datos\`.
3. **No borres** la que ya exista: renómbrala a `atrio.sqlite3.anterior` antes de copiar.
4. Abre ATRIO y verifica el número de grupos en Ajustes.

Si además tienes documentos de Normateca, copia `normateca.sqlite3` y la carpeta
`normateca\` dentro de `datos\`.

---

## 5. Reglas que ATRIO respeta siempre

- **No mezcla** demo y real: son carpetas distintas, seleccionadas por `ATRIO_DATA_DIR`.
- **No borra** ni sobrescribe la base al importar: toda carga es aditiva y queda registrada
  en la tabla `events` con un `operation_id`.
- **No duplica** grupos: cada grupo tiene una huella SHA-256; reimportar el mismo Excel
  deja el mismo número de grupos (comprobado: 9 → 9).
- **No inventa** información institucional: si falta un archivo, lo dice y no lo sustituye.

---

## 6. Cómo volver al demo (si quieres comparar)

Cierra ATRIO y abre **`INICIAR_ATRIO_DEMO.bat`**. Trabaja sobre `datos_demo\` y no toca
tus datos reales. Para regresar, cierra y abre **`INICIAR_ATRIO.bat`**.

---

## 7. Comprobación rápida por consola

```bat
REM ¿cuántos grupos hay en la base real?
.venv\Scripts\python.exe -c "import centro;print('carpeta:',centro.DATA);print('grupos:',len(centro.groups()))"
```

Debe imprimir `carpeta: ...\datos` y el número real de grupos de tu programación.

```bat
REM ¿qué archivos institucionales faltan?
.venv\Scripts\python.exe preparar_operacion_real.py
```

---

## 8. Cómo actualizar la Programación de Cursos (corregido)

Antes, en la primera carga real ATRIO se detenía con el mensaje
*«No existe una programación anterior para respaldar»*, porque el respaldo se exigía
incluso cuando todavía no había ningún archivo. Eso ya está corregido.

### 8.1 Primera carga (no hay programación todavía)

1. Abre ATRIO con `INICIAR_ATRIO.bat`.
2. Ve a **Ajustes → Recursos · archivos y plantillas con respaldo**.
3. En «Recurso a actualizar» elige **Programación**.
4. Selecciona tu `PROGRAMACION DE CURSOS.xlsx` y pulsa **Validar y guardar recurso**.
5. ATRIO valida el Excel, lo guarda, importa los grupos y recarga la pantalla.
   Verás: *«Programación actualizada: N grupos vigentes en la base»* y la etiqueta
   **MODO OPERACIÓN REAL · Grupos: N**.

Si el Excel no es válido, ATRIO no reemplaza nada y explica el error (hoja, fila,
fechas o duración).

### 8.2 Actualización posterior (ya hay una programación cargada)

Tienes dos caminos equivalentes:

**A. Desde la interfaz:** Ajustes → Recursos → Programación → subir el nuevo Excel →
**Validar y guardar recurso**. La versión anterior queda respaldada automáticamente en
`datos\versiones\` y los cambios se ven al instante.

**B. Copiando el archivo:** sustituye `datos\recursos\PROGRAMACION DE CURSOS.xlsx` y
reinicia ATRIO. Al iniciar, ATRIO compara la huella SHA-256 del archivo con la última
importada; si cambió, **reimporta solo** y muestra los grupos actualizados. No hace falta
borrar la base ni volver a capturar nada.

### 8.3 Qué pasa con los cursos que ya no vienen en el Excel

No se borran. Quedan marcados como *«Pendiente de reprogramación · no incluido en esta
actualización»* y se conservan para consulta y reprogramación. ATRIO nunca interpreta una
ausencia como cancelación.

### 8.4 Qué pasa si cambia un curso existente

- Si cambian fechas, duración, horario o aula: se actualiza el grupo y se registra el
  evento «Programación actualizada» con los campos modificados.
- Si cambian las horas, el grupo queda marcado con `requiere_revision_horas` para que
  revises el PEA antes de generar.
- Si cambia el nombre del curso: se conserva el grupo anterior como antecedente y se crea
  uno nuevo que exige PEA nuevo (no se reutiliza el PEA del nombre anterior).

### 8.5 Comprobación

En **Ajustes** la etiqueta debe decir `MODO OPERACIÓN REAL` y el número de grupos debe
coincidir con tu programación. En **Programación** deben aparecer tus cursos y docentes.
