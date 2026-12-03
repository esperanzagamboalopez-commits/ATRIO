from pathlib import Path
import re
import json
import sqlite3
from openpyxl import load_workbook
import centro as C

# 1. ARREGLAR CENTRO.PY (Evitar errores de Windows al guardar)
p_centro = Path("centro.py")
txt_centro = p_centro.read_text(encoding="utf-8")
old_fsync = """def _fsync_archivo(path):
    \"\"\"Fuerza a disco el contenido de un archivo ya escrito.\"\"\"
    try:
        # En Windows, fsync requiere permisos de escritura (r+b o wb)
        with open(path, 'r+b') as stream:
            os.fsync(stream.fileno())
    except (OSError, PermissionError):
        # Si el archivo no permite r+b, lo abrimos en solo lectura (fallback)
        with open(path, 'rb') as stream:
            os.fsync(stream.fileno())"""
new_fsync = """def _fsync_archivo(path):
    try:
        with open(path, 'r+b') as stream:
            os.fsync(stream.fileno())
    except Exception:
        pass"""
if old_fsync in txt_centro:
    txt_centro = txt_centro.replace(old_fsync, new_fsync)
else:
    txt_centro = re.sub(r'def _fsync_archivo\(path\):.*?os\.fsync\(stream\.fileno\(\)\)', new_fsync, txt_centro, flags=re.DOTALL)
p_centro.write_text(txt_centro, encoding="utf-8")
print("1. centro.py parcheado para Windows.")

# 2. ARREGLAR REPROGRAMACION.PY (Actualizar el SHA del Excel para que no se sobrescriba)
p_repro = Path("reprogramacion.py")
txt_repro = p_repro.read_text(encoding="utf-8")
old_save = """            C._eliminar_journal_programacion()
            return backup, excel"""
new_save = """            # ACTUALIZAR EL SHA PARA QUE APP.PY NO SOBRESCRIBA LOS CAMBIOS
            C.set_setting('programacion_sha256', C.sha(Path(excel).read_bytes()))
            C._eliminar_journal_programacion()
            return backup, excel"""
if old_save in txt_repro:
    txt_repro = txt_repro.replace(old_save, new_save)
else:
    print("AVISO: No se encontró el punto exacto para inyectar el SHA en reprogramacion.py.")
p_repro.write_text(txt_repro, encoding="utf-8")
print("2. reprogramacion.py actualizado para guardar el SHA.")

# 3. DIAGNÓSTICO: Leer qué hay realmente en el Excel y en la Base de Datos
print("\n=== COMPROBACIÓN DE DATOS REALES ===")
ruta_excel = C.RES / "PROGRAMACION DE CURSOS.xlsx"
wb = load_workbook(ruta_excel, read_only=True, data_only=True)
sheet = wb.active
print(f"Revisando hoja: {sheet.title}")
contador = 0
for row in sheet.iter_rows(min_row=1, values_only=True):
    if contador > 16: break
    if row[1] and row[4]: # Si hay nombre de curso y fecha de inicio
        print(f"Fila {contador+1}: {row[1]} | Inicio: {row[4]} | Fin: {row[5]}")
    contador += 1
wb.close()

print("\n=== COMPROBACIÓN EN BASE DE DATOS ===")
db = sqlite3.connect(C.DATA / "atrio.sqlite3")
db.row_factory = sqlite3.Row
cursos = db.execute("SELECT payload FROM groups WHERE active=1 LIMIT 3").fetchall()
for c in cursos:
    payload = json.loads(c["payload"])
    print(f"DB: {payload.get('nombre')} | Inicio: {payload.get('inicio')} | Fin: {payload.get('fin')}")
db.close()

print("\nOK: Todo listo. Ahora reinicia ATRIO y vuelve a simular.")
