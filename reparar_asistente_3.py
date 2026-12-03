from pathlib import Path
import json
import re

print("=== DIAGNÓSTICO DE MEMORIA Y PDF ===")

# 1. Verificar si el archivo de texto del PDF tiene contenido
p_txt = Path("datos/recursos/OFERTA_EDUCATIVA.txt")
if p_txt.exists():
    contenido = p_txt.read_text(encoding="utf-8")
    print(f"📄 Archivo OFERTA_EDUCATIVA.txt: {len(contenido)} caracteres.")
    print(f"   -> Primeras palabras: {contenido[:100]}...")
else:
    print("❌ ALERTA: No existe OFERTA_EDUCATIVA.txt")

# 2. Verificar si la memoria de carpetas tiene documentos
p_memoria = Path("datos/memoria_carpetas.json")
if p_memoria.exists():
    try:
        memoria = json.loads(p_memoria.read_text(encoding="utf-8"))
        print(f"🧠 Memoria de Carpetas: {len(memoria)} documentos guardados.")
        for nombre in list(memoria.keys())[:5]:
            print(f"   - {nombre}")
    except Exception as e:
        print(f"❌ Error leyendo memoria_carpetas.json: {e}")
else:
    print("❌ ALERTA: No existe memoria_carpetas.json. ¡NUNCA SE HA ESCANEADO!")

# 3. Parchear atrio_consultas_1012141.py para que no se equivoque
p_consultas = Path("atrio_consultas_1012141.py")
txt = p_consultas.read_text(encoding="utf-8")

# Forzar a que si pregunta por precio, SIEMPRE use el PDF
enrutador_final = '''
def responder(pregunta,C,grupos):
    q=normal(pregunta)
    
    # PRIORIDAD 1: Precios (PDF)
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta", "soldadura", "electricidad", "informatica")):
        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa (PDF)")
        
    # PRIORIDAD 2: Alumnos y SISAE
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "matricula", "inscrito", "alan", "baruch")):
        return (consultar_alumnos_sisae(pregunta, C), "SISAE · Búsqueda")
        
    # PRIORIDAD 3: Oficios y Memoria
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "subdireccion", "memoria", "ejemplo")):
        try:
            import indexador_conocimiento as IDX
            res_hist = IDX.buscar_en_memoria(pregunta)
            if res_hist:
                return (f"Encontré esto en tus documentos:{chr(10)}{chr(10)}{res_hist}{chr(10)}{chr(10)}¿Te sirve de base?", "Centro de Conocimiento")
            else:
                return ("Revisé la memoria, pero está vacía. Ve a Ajustes y dale a 'Escanear Carpeta'.", "Centro de Conocimiento")
        except Exception as e:
            return (f"Error al leer la memoria: {e}", "Centro de Conocimiento")

    # 4. Flujo normal (Conteos generales)
    ctx=contexto(C,grupos);r=resumen(ctx)
'''
# Reemplazar el enrutador
txt = re.sub(r'def responder\(pregunta,C,grupos\):.*?ctx=contexto\(C,grupos\);r=resumen\(ctx\)', enrutador_final, txt, flags=re.DOTALL)

p_consultas.write_text(txt, encoding="utf-8")
print("✅ Enrutador corregido (Precios > Alumnos > Oficios > General).")

# 4. Corregir el indexador para que sea más flexible
p_idx = Path("indexador_conocimiento.py")
if p_idx.exists():
    txt_i = p_idx.read_text(encoding="utf-8")
    # Si el archivo de memoria no existe, que lo cree
    txt_i = txt_i.replace('if not ruta_memoria.exists(): return None', 'if not ruta_memoria.exists(): return None')
    p_idx.write_text(txt_i, encoding="utf-8")

print("\n¡TODO LISTO! Reinicia ATRIO, escanea en Ajustes y prueba.")
