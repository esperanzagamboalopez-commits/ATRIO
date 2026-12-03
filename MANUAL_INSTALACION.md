# ATRIO · Manual de instalación (Windows 10 y 11)

**Jefatura de Capacitación — CECATI N.º 31, Coatzacoalcos, Veracruz**

Este manual permite instalar ATRIO en una computadora Windows 10 u 11 sin depender de
ninguna plataforma externa. Al terminar, ATRIO abrirá con doble clic y funcionará en el
navegador con datos locales.

---

## 1. Requisitos del equipo

| Elemento | Mínimo | Recomendado |
|---|---|---|
| Sistema operativo | Windows 10 (64 bits) | Windows 11 (64 bits) |
| Memoria RAM | 4 GB | 8 GB |
| Espacio libre en disco | 1.5 GB | 3 GB |
| Procesador | 2 núcleos | 4 núcleos |
| Navegador | Edge, Chrome o Firefox actualizado | Edge o Chrome |
| Conexión a Internet | Solo durante la instalación | No necesaria para operar |

ATRIO **no requiere** servidores externos, servicios en la nube, bases de datos remotas ni
credenciales de terceros para funcionar. Todo se ejecuta en la computadora local.

---

## 2. Instalar Python (solo si no está instalado)

1. Abra el navegador y entre a **https://www.python.org/downloads/windows/**
2. Descargue **Python 3.12.x** (64 bits, "Windows installer").
3. Ejecute el instalador y **marque obligatoriamente la casilla**
   `Add python.exe to PATH` en la primera pantalla.
4. Pulse `Install Now` y espere a que termine.
5. Verifique la instalación: abra **Símbolo del sistema** y escriba:

   ```bat
   py -3 --version
   ```

   Debe responder algo como `Python 3.12.x`. Si responde `python --version`, también es válido.

> Si el comando no se reconoce, reinstale Python marcando `Add python.exe to PATH`.

---

## 3. Instalar ATRIO

1. Descomprima el paquete `ATRIO_ENTREGA_*.zip` en una carpeta **sin acentos ni espacios**,
   por ejemplo:

   ```text
   C:\ATRIO
   ```

   > Importante: no lo descomprima dentro de `Descargas` ni en `OneDrive`, porque la
   > sincronización puede bloquear la base de datos mientras ATRIO está abierto.

2. Abra la carpeta `C:\ATRIO` y haga **doble clic en `INSTALAR_ATRIO.bat`**.

3. El instalador realizará automáticamente:
   - Localizar Python (`py -3` o `python`).
   - Crear el entorno virtual `.venv` dentro de la carpeta de ATRIO.
   - Actualizar `pip`.
   - Instalar las dependencias de `requirements.txt` con versiones fijas.
   - Crear `.streamlit\secrets.toml` y pedirle una **contraseña de acceso**.
     - Escriba la contraseña que usará el personal autorizado.
     - Si deja el campo vacío, se usará la contraseña provisional `atrio`
       (cámbiela antes de operar con datos reales).

4. Al finalizar verá el mensaje:

   ```text
   INSTALACION TERMINADA.
   Ejecute INICIAR_ATRIO.bat para abrir ATRIO.
   ```

---

## 4. Iniciar ATRIO

1. Haga **doble clic en `INICIAR_ATRIO.bat`**.
2. Se abrirá una ventana negra (consola) que mantiene ATRIO en ejecución.
   **No la cierre mientras trabaje.**
3. El navegador se abrirá automáticamente en `http://localhost:8501`.
4. Introduzca la contraseña definida durante la instalación.

> Para **cerrar** ATRIO: cierre la pestaña del navegador y luego cierre la ventana negra
> (o presione `Ctrl + C` dentro de ella).

---

## 5. Modo demostración (datos ficticios)

Para conocer ATRIO sin datos institucionales:

1. Haga doble clic en **`INICIAR_ATRIO_DEMO.bat`**.
2. La primera vez se generará automáticamente la carpeta `datos_demo` con 9 grupos y
   89 inscripciones **ficticias**.
3. ATRIO abrirá en `http://localhost:8502`.

El modo demostración **nunca** toca la carpeta `datos` (operación real). Ambos mundos
están separados por la variable de entorno `ATRIO_DATA_DIR`.

---

## 6. Verificar la instalación

Abra una consola dentro de `C:\ATRIO` y ejecute:

```bat
.venv\Scripts\python.exe verificar_instalacion.py
```

El verificador revisa en 6 secciones:

1. Versión de Python (≥ 3.10).
2. Dependencias obligatorias y opcionales.
3. Importación de los 24 módulos del proyecto.
4. Presencia de datos y recursos.
5. Integridad de SQLite y número de grupos registrados.
6. Suite de pruebas automatizadas (125 pruebas).

Resultado esperado: `PROBLEMAS CRITICOS: 0` y `125 passed`.
Para omitir la suite use `--sin-pruebas`.

---

## 7. Estructura de carpetas

```text
C:\ATRIO\
├─ app.py                     Punto de entrada de ATRIO
├─ centro.py                  Núcleo de datos (SQLite, importaciones, respaldos)
├─ tema.py / interfaz.py      Sistema visual (9 temas) y menú
├─ normateca.py / normateca_ui.py   Motor y pantalla de la Normateca DGCFT
├─ hoja2..hoja5.html          Vistas HTML de Programación y control
├─ puente\index.html          Componente que muestra las hojas dentro de Streamlit
├─ tests\                     125 pruebas automatizadas
├─ datos\                     DATOS REALES (se crea con preparar_operacion_real.py)
│  ├─ atrio.sqlite3           Base de datos operativa
│  ├─ normateca.sqlite3       Base de la Normateca
│  ├─ normateca\              PDFs normativos
│  ├─ recursos\               Plantillas institucionales
│  ├─ salidas\                Documentos generados
│  └─ versiones\              Versiones y respaldos internos
├─ datos_demo\                Datos ficticios (solo demostración)
├─ respaldos\                 Respaldos ZIP generados por RESPALDAR_ATRIO.bat
├─ .streamlit\secrets.toml    Contraseña de acceso (no compartir)
├─ INSTALAR_ATRIO.bat
├─ INICIAR_ATRIO.bat
├─ INICIAR_ATRIO_DEMO.bat
├─ RESPALDAR_ATRIO.bat
├─ ACTUALIZAR_ATRIO.bat
├─ preparar_operacion_real.py
└─ verificar_instalacion.py
```

---

## 8. Preparar la operación real

Antes de trabajar con datos del plantel:

1. Ejecute:

   ```bat
   .venv\Scripts\python.exe preparar_operacion_real.py
   ```

2. El script crea la estructura `datos\` **sin sobrescribir** ninguna base existente y le
   indica qué archivos institucionales faltan.

3. Coloque los archivos solicitados en `datos\recursos\` (ver `MANUAL_OPERACION.md`,
   sección 2).

4. Vuelva a ejecutar el script hasta que indique que no faltan recursos obligatorios.

---

## 9. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Python no se reconoce` | Python no está en PATH | Reinstalar marcando `Add python.exe to PATH` |
| `No se pudo crear el entorno virtual` | Permisos o antivirus | Ejecutar el `.bat` como administrador |
| `pip install` falla por red | Sin Internet o proxy | Conectar a Internet y reintentar `INSTALAR_ATRIO.bat` |
| El navegador no abre | Puerto ocupado | Cerrar otra instancia de ATRIO y reintentar |
| `Access denied` al iniciar | Contraseña incorrecta | Revisar `.streamlit\secrets.toml` |
| Base de datos bloqueada | ATRIO abierto dos veces | Cerrar todas las consolas y abrir una sola |
| `ModuleNotFoundError` | Dependencias incompletas | Ejecutar `ACTUALIZAR_ATRIO.bat` |

Los errores de ejecución se registran en la consola y en `datos\salidas\` cuando el módulo
correspondiente lo permite.

---

## 10. Actualizar ATRIO

Cuando reciba una nueva versión:

1. Haga doble clic en **`RESPALDAR_ATRIO.bat`** (genera un ZIP en `respaldos\`).
2. Reemplace los archivos de programa (`.py`, `.html`, `.bat`, `requirements*.txt`),
   **conservando** las carpetas `datos\`, `datos_demo\` y `.streamlit\`.
3. Haga doble clic en **`ACTUALIZAR_ATRIO.bat`**.
   - Crea un respaldo automático.
   - Actualiza dependencias.
   - Ejecuta `verificar_instalacion.py`.

---

## 11. Desinstalar

ATRIO no escribe en el registro de Windows ni instala servicios. Para desinstalarlo:

1. Cierre ATRIO.
2. Haga una copia de `datos\` si desea conservar la información.
3. Elimine la carpeta `C:\ATRIO`.

Python puede permanecer instalado; no interfiere con otros programas.
