import sqlite3
import json
from pathlib import Path
from datetime import datetime
from openpyxl import load_workbook
import centro as C

print("=== DIAGNÓSTICO DE GUARDADO ===")
ruta_excel = C.RES / "PROGRAMACION DE CURSOS.xlsx"
print(f"Ruta del Excel que modifica ATRIO:\n{ruta_excel}")
if not ruta_excel.exists():
    print("ERROR: El archivo Excel no existe en la ruta esperada.")
    exit(1)

# Conectar a la base de datos (CORREGIDO: se usa 'id' en lugar de 'group_id')
db = sqlite3.connect(C.DATA / "atrio.sqlite3")
db.row_factory = sqlite3.Row
cambios_db = db.execute("SELECT id, payload FROM groups").fetchall()
db.close()

try:
    wb = load_workbook(ruta_excel)
    actualizados = 0
    for row in cambios_db:
        payload = json.loads(row["payload"])
        hoja = payload.get("hoja")
        fila = payload.get("fila")
        if not hoja or not fila or hoja not in wb.sheetnames:
            continue
            
        ws = wb[hoja]
        # Verificamos si el nombre en el Excel coincide con el de la base de datos
        nombre_en_excel = str(ws.cell(fila, 2).value).strip()
        nombre_en_db = str(payload.get("nombre")).strip()
        
        inicio_excel = str(ws.cell(fila, 5).value)[:10]
        fin_excel = str(ws.cell(fila, 6).value)[:10]
        horas_excel = float(ws.cell(fila, 7).value or 0)
        
        if (nombre_en_excel != nombre_en_db or inicio_excel != payload.get("inicio") or 
            fin_excel != payload.get("fin") or horas_excel != float(payload.get("duracion"))):
            
            ws.cell(fila, 2).value = nombre_en_db
            # Convertir fecha de string YYYY-MM-DD a formato Excel
            y, m, d = payload.get("inicio").split("-")
            ws.cell(fila, 5).value = datetime(int(y), int(m), int(d))
            y, m, d = payload.get("fin").split("-")
            ws.cell(fila, 6).value = datetime(int(y), int(m), int(d))
            ws.cell(fila, 7).value = float(payload.get("duracion"))
            actualizados += 1

    if actualizados > 0:
        wb.save(ruta_excel)
        print(f"OK: ¡Se forzó el guardado en el Excel! Se actualizaron {actualizados} fila(s).")
    else:
        print("OK: El Excel ya estaba actualizado, no se requirieron cambios.")

except PermissionError:
    print("ERROR: El archivo Excel está ABIERTO. Por favor, ciérralo en tu computadora y vuelve a correr este script.")
except Exception as e:
    print(f"ERROR inesperado al guardar el Excel: {e}")
