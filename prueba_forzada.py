import centro as C
import reprogramacion as R
from datetime import date, timedelta
import json
from openpyxl import load_workbook

print("=== DIAGNÓSTICO FORZADO DE REPROGRAMACIÓN ===")
print("1. Leyendo grupos de la base de datos...")
grupos = C.groups()
if not grupos:
    print("No hay grupos.")
    exit()

curso = grupos[0]
print(f"Curso original: {curso['nombre']} | Inicio: {curso['inicio']} | Fin: {curso['fin']}")

print("2. Calculando nueva fecha de término (+7 días)...")
nuevo_fin = (date.fromisoformat(curso['fin']) + timedelta(days=7)).isoformat()
print(f"Nueva fecha de término a aplicar: {nuevo_fin}")

# Creamos el diccionario de cambios manualmente
cambios = [{
    "id": curso["id"], "fingerprint": curso["fingerprint"],
    "hoja": curso["hoja"], "fila": curso["fila"], "curso": curso["nombre"],
    "horas": curso["duracion"], "inicio_anterior": curso["inicio"],
    "fin_anterior": curso["fin"], "inicio_nuevo": curso["inicio"],
    "fin_nuevo": nuevo_fin, "horario": curso["horario"],
    "nombre_nuevo": curso["nombre"], "horas_nuevas": curso["duracion"]
}]

print("3. Aplicando cambios en el Excel y la Base de Datos...")
try:
    backup, archivo = R._actualizar_excel_y_db(cambios)
    print(f"✅ ¡Guardado exitoso! Respaldo creado en: {backup.name}")
except Exception as e:
    print(f"❌ ERROR AL GUARDAR: {e}")

print("\n4. Comprobando el archivo Excel directamente...")
try:
    wb = load_workbook(C.RES / 'PROGRAMACION DE CURSOS.xlsx')
    ws = wb[curso['hoja']]
    celda_fin = ws.cell(curso['fila'], 6).value
    print(f"El archivo Excel dice que el término es: {celda_fin}")
    wb.close()
except Exception as e:
    print(f"❌ Error al leer el Excel: {e}")

print("\n5. Comprobando la Base de Datos...")
grupo_actualizado = next((g for g in C.groups() if g['id'] == curso['id']), None)
if grupo_actualizado:
    print(f"La base de datos dice que el término es: {grupo_actualizado['fin']}")
