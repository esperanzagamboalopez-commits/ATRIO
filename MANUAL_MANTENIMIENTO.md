# ATRIO · Manual de mantenimiento

**Jefatura de Capacitación — CECATI N.º 31, Coatzacoalcos, Veracruz**

Este manual explica cómo respaldar, restaurar, actualizar, diagnosticar y ampliar ATRIO
sin depender de la plataforma donde fue desarrollado.

---

## 1. Respaldo

### Respaldo manual (recomendado a diario)

Haga doble clic en **`RESPALDAR_ATRIO.bat`**. El script:

1. Obtiene la fecha y hora local (`wmic os get localdatetime`).
2. Genera `respaldos\ATRIO_RESPALDO_AAAAMMDD_HHMMSS.zip`.
3. Incluye:
   - Copia consistente de `atrio.sqlite3` (usa `sqlite3.Connection.backup`, no copia en
     caliente un archivo abierto).
   - `normateca.sqlite3` (copia consistente; no existe una carpeta `datos\normateca\`).
   - La carpeta `datos\DATOS_AUDITORIA_SISAE\` completa (auditoría SISAE).
   - `datos\borradores_reprogramacion.json`.
   - `datos\recursos\`, `datos\salidas\` y `datos\versiones\`.
   - Un manifiesto `MANIFIESTO_RESPALDO.json` con la lista de archivos incluidos
     y de los que faltaban al momento del respaldo.
   - Nunca incluye `.streamlit\secrets.toml` (contraseña y llave de Gemini),
     `datos\memoria_carpetas.json` (también contiene la llave; ATRIO lo
     regenera solo) ni archivos `*.lock`.

### Respaldo desde el código

```python
import centro
open("respaldo.zip", "wb").write(centro.backup())
```

`centro.backup()` crea primero una copia temporal consistente de SQLite y luego arma el
ZIP, de modo que el respaldo es válido aunque ATRIO esté en uso.

### Verificación del respaldo

1. Abra el ZIP y confirme que contiene `atrio.sqlite3`.
2. Compruebe el tamaño (no debe ser 0 KB).
3. Guarde una copia fuera del equipo (USB o carpeta institucional).

---

## 2. Restauración

### Restauración desde ATRIO (recomendada)

1. En ATRIO, vaya a **Respaldos** y suba el archivo ZIP del respaldo.
2. Marque la casilla de confirmación y pulse **Restaurar este respaldo**.
3. Antes de tocar nada, ATRIO guarda un respaldo de seguridad del estado
   actual en `datos\versiones\RESPALDO_ANTES_DE_RESTAURAR_*.zip`.
4. La restauración se niega si hay trabajos de PEA en curso o si el ZIP no
   es un respaldo válido (sin manifiesto o sin `atrio.sqlite3`).
5. Cierre ATRIO y vuelva a abrirlo con `INICIAR_ATRIO.bat`.
6. Verifique el número de grupos en **Programación** y la integridad con
   `.venv\Scripts\python.exe verificar_instalacion.py`.
7. La restauración no toca `.streamlit\secrets.toml`: la contraseña y la
   llave de Gemini quedan como estaban.

### Restauración manual (alternativa, si la app no abre)

1. Cierre ATRIO.
2. Renombre la carpeta actual `datos\` a `datos_antes_de_restaurar\`.
3. Descomprima el respaldo y coloque su contenido en `datos\`.
4. Abra ATRIO con `INICIAR_ATRIO.bat`.
5. Verifique:
   - Número de grupos en **Programación**.
   - Integridad con `.venv\Scripts\python.exe verificar_instalacion.py`.

### Reversión (rollback)

Si la restauración no es satisfactoria:

1. Cierre ATRIO.
2. Elimine `datos\`.
3. Renombre `datos_antes_de_restaurar\` a `datos\`.
4. Abra ATRIO nuevamente.

Ningún respaldo se elimina automáticamente: la reversión siempre es posible mientras
conserve los ZIP.

---

## 3. Actualización

1. `RESPALDAR_ATRIO.bat`.
2. Reemplazar archivos de programa conservando `datos\`, `datos_demo\` y `.streamlit\`.
3. `ACTUALIZAR_ATRIO.bat` (respalda, actualiza dependencias y verifica).

Si una actualización falla:

1. Restaure el respaldo generado en el paso 1.
2. Restaure la versión anterior de los archivos de programa.

---

## 4. Diagnóstico

### Verificador integral

```bat
.venv\Scripts\python.exe verificar_instalacion.py
```

Secciones: Python, dependencias, importación de módulos, datos y recursos, SQLite,
pruebas automatizadas.

### Pruebas automatizadas

```bat
.venv\Scripts\python.exe -m pytest -q
```

Deben pasar **125 pruebas**. Para ver detalle:

```bat
.venv\Scripts\python.exe -m pytest -v
```

### Integridad de la base de datos

```bat
.venv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect('datos/atrio.sqlite3');print(c.execute('PRAGMA integrity_check').fetchone())"
```

Debe responder `('ok',)`.

### Registro de eventos

La tabla `events` guarda operaciones con `operation_id`, fecha y detalle. Es la auditoría
de importaciones, reprogramaciones y cambios de estado.

```bat
.venv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect('datos/atrio.sqlite3');[print(r) for r in c.execute('select id,fecha,tipo,detalle from events order by id desc limit 20')]"
```

---

## 5. Estructura del código y responsabilidades

| Archivo | Responsabilidad |
|---|---|
| `app.py` | Punto de entrada, menú de 22 módulos, despacho |
| `centro.py` | Núcleo de datos: SQLite, importaciones, respaldos, PEA, SISAE |
| `tema.py` | Catálogo de 9 temas y variables CSS |
| `interfaz.py` | CSS global, menú visual, iconos, capas glass |
| `hojas.py` | Puente entre Streamlit y las vistas HTML |
| `hoja2.html` … `hoja5.html` | Vistas de Programación y control escolar |
| `puente/index.html` | Componente iframe que hospeda las hojas |
| `normateca.py` | Motor RAG (ingesta, OCR, FTS5, TF-IDF, vigencia) |
| `normateca_ui.py` | Pantalla de la Normateca (5 pestañas) |
| `asistente_atrio_101214.py` | Asistente en lenguaje natural |
| `calendario.py` | Calendario, categorías, eventos |
| `reprogramacion.py` | Reprogramación y cascada |
| `identidad_programacion.py` | Huellas y conciliación de grupos |
| `bloqueos.py` | Bloqueo de archivo entre procesos |
| `acceso.py` | Contraseña de acceso |
| `tests\` | 125 pruebas automatizadas |

El inventario completo módulo → archivo → estilos está en `INVENTARIO_MODULOS.md`.

---

## 6. Dónde se guardan los estilos

- **Variables de color y tipografía**: `tema.py` (`PRESETS`, `root_css`, `tematizar`).
- **CSS global, menú y glass**: `interfaz.py` (`GLASS_CSS`, `MENU_CSS`, `OVERRIDE_CSS`,
  `GLASS_LAYERS_CSS`).
- **Estilos de las hojas HTML**: dentro de cada `hojaN.html` (bloque `<style>`), que recibe
  las variables `--atrio-*` inyectadas por `hojas.show()`.
- **Estilos de la Normateca**: `normateca_ui._css()`.
- **Estilos del inicio**: `inicio.html` y `tablero_inicio.py`.

Para cambiar un color en los 9 temas, edite `PRESETS` en `tema.py`. Para un ajuste
puntual de una hoja, edite su `<style>`.

---

## 7. Cómo agregar un módulo nuevo

1. Cree `mi_modulo.py` con una función `panel()`.
2. En `app.py`:
   - Agregue el nombre a `PAGES`.
   - Agregue el despacho `elif nav == 'Mi módulo': MM.panel(...)`.
3. En `interfaz.py`, agregue el icono en `_ICONOS_MENU`.
4. Agregue una prueba en `tests\`.
5. Ejecute `pytest -q` y `verificar_instalacion.py`.

No modifique Inicio ni la tipografía de Panorama de Capacitación sin autorización.

---

## 8. Seguridad de la información

- **Contraseña**: `acceso.py` lee `st.secrets['ATRIO_PASSWORD']` y luego
  `os.getenv('ATRIO_PASSWORD')`. Usa `hmac.compare_digest`. No hay contraseña por defecto
  en el código; la provisional `atrio` solo se escribe en `secrets.toml` durante la
  instalación y debe cambiarse.
- **Llaves y API**: no hay contraseñas ni claves escritas en el código. `google-genai` es
  opcional y se activa solo si existe una llave en el entorno.
- **Datos personales**: no publique CURP, matrículas ni listas nominales. Los respaldos
  contienen información confidencial: guárdelos en medios institucionales.
- **Normateca**: el texto de los PDFs se sanitiza contra inyección de instrucciones.

---

## 9. Limitaciones conocidas

1. **Capturas en entorno headless**: en el entorno de desarrollo sin pantalla, los iframes
   de Streamlit (Programación, Inicio) no se componen visualmente en capturas
   automatizadas. Se comprobó que el HTML se genera correctamente (9 tarjetas, filtros
   operativos vía DOM). En Windows con navegador real se muestran normalmente.
2. **`ACM_Asistencia_Plantilla.xlsx`**: no incluido; debe proporcionarlo el plantel.
3. **`google-genai`**: opcional. Sin llave, el asistente usa el motor local de Normateca y
   reglas; no falla.
4. **OCR**: requiere Tesseract instalado si se cargan PDFs escaneados. En Windows se
   instala aparte (`https://github.com/UB-Mannheim/tesseract/wiki`) con idiomas spa y eng.

---

## 10. Contacto técnico

Conserve junto a este manual:

- Versión de ATRIO y fecha de entrega.
- SHA-256 del ZIP entregado.
- Copia de `requirements.txt`.
- Último respaldo verificado.
