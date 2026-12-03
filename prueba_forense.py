import centro as C
from openpyxl import load_workbook
import traceback

print("=== PRUEBA DE ESCRITURA DIRECTA ===")
ruta = C.RES / "PROGRAMACION DE CURSOS.xlsx"
print(f"Ruta del archivo: {ruta}")

try:
    print("1. Abriendo el Excel...")
    wb = load_workbook(ruta)
    ws = wb.active
    print(f"   Hoja activa: {ws.title}")
    
    print("2. Intentando escribir en la celda Z1...")
    ws["Z1"] = "PRUEBA_EXITOSA"
    
    print("3. Guardando el archivo...")
    wb.save(ruta)
    wb.close()
    print("   ¡El archivo se guardó sin errores de Windows!")
    
    print("4. Leyendo de vuelta para comprobar...")
    wb_lectura = load_workbook(ruta, read_only=True)
    valor = wb_lectura.active["Z1"].value
    wb_lectura.close()
    
    if valor == "PRUEBA_EXITOSA":
        print("✅ ¡ÉXITO TOTAL! Windows permite escribir en el Excel.")
    else:
        print("⚠️ El valor no se guardó. Algo está borrando los cambios.")
        
    print("5. Limpiando la celda de prueba...")
    wb_limpieza = load_workbook(ruta)
    wb_limpieza.active["Z1"] = None
    wb_limpieza.save(ruta)
    wb_limpieza.close()
    print("✅ Prueba terminada.")

except Exception as e:
    print("\n❌ ERROR CRÍTICO AL ESCRIBIR:")
    traceback.print_exc()
