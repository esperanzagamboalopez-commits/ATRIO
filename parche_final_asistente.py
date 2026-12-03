from pathlib import Path
import re

print("=== CONFIGURACIÓN FINAL: PDF Y MEMORIA HISTÓRICA ===")

# 1. Validar que el texto del PDF exista y tenga contenido
p_txt = Path("datos/recursos/OFERTA_EDUCATIVA.txt")
if p_txt.exists():
    contenido = p_txt.read_text(encoding="utf-8")
    print(f"✅ Archivo de texto de Oferta Educativa encontrado ({len(contenido)} caracteres).")
else:
    print("❌ ALERTA: No existe OFERTA_EDUCATIVA.txt. Revisa que el PDF se haya procesado.")
    # Intentar extraerlo de nuevo si el PDF existe
    ruta_pdf = Path("datos/recursos/OFERTA_EDUCATIVA.pdf.pdf")
    if ruta_pdf.exists():
        import fitz
        doc = fitz.open(ruta_pdf)
        texto = "".join([p.get_text() for p in doc])
        p_txt.write_text(texto, encoding="utf-8")
        print(f"✅ Se extrajo de nuevo el texto del PDF ({len(texto)} caracteres).")

# 2. Parchear el enrutador del Asistente (atrio_consultas_1012141.py)
p_consultas = Path("atrio_consultas_1012141.py")
txt = p_consultas.read_text(encoding="utf-8")

# Asegurarnos de que la función de PDF sea súper simple y efectiva
funcion_pdf = '''
def buscar_en_oferta_pdf(pregunta):
    from pathlib import Path
    import unicodedata
    import re
    
    def normalizar(t):
        t = unicodedata.normalize('NFKD', str(t).lower())
        return ''.join(c for c in t if not unicodedata.combining(c))

    ruta = Path("datos/recursos/OFERTA_EDUCATIVA.txt")
    if not ruta.exists(): return "El archivo de Oferta Educativa no se ha cargado."
    
    texto = ruta.read_text(encoding="utf-8")
    lineas = texto.split(chr(10))
    
    # Sacar palabras clave de la pregunta
    stop = {"cuanto", "cuesta", "precio", "costo", "vale", "curso", "del", "los", "las", "para", "por", "que"}
    palabras = [normalizar(p) for p in re.findall(r'[A-Za-záéíóúñ]{4,}', pregunta) if normalizar(p) not in stop]
    
    if not palabras:
        return f"Dime el nombre del curso y buscaré su precio. Aquí hay un ejemplo de tu oferta:{chr(10)}{texto[:500]}..."
        
    termino_buscado = palabras[0]
    
    for i, linea in enumerate(lineas):
        if termino_buscado in normalizar(linea):
            contexto = chr(10).join(lineas[max(0, i-3):i+4])
            return f"Encontré esto en tu Oferta Educativa para '{termino_buscado}':{chr(10)}{chr(10)}{contexto}"
            
    return f"Encontré tu archivo de oferta, pero no la palabra '{termino_buscado}'. Revisa si el curso se llama distinto."
'''
# Reemplazar la función del PDF
txt = re.sub(r'def buscar_en_oferta_pdf.*?(?=def |\Z)', funcion_pdf + "\n\n", txt, flags=re.DOTALL)

# Inyectar la búsqueda de memoria para oficios
enrutador = '''
def responder(pregunta,C,grupos):
    q=normal(pregunta)
    
    # 1. Alumnos y SISAE
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "matricula", "inscrito")):
        return (consultar_alumnos_sisae(pregunta, C), "SISAE · Búsqueda")
        
    # 2. Precios y Oferta
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta")):
        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa (PDF)")

    # 3. Oficios y Memoria (Centro de Conocimiento)
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "subdireccion", "memoria", "ejemplo")):
        try:
            import indexador_conocimiento as IDX
            res_hist = IDX.buscar_en_memoria(pregunta)
            if res_hist:
                return (f"Encontré esto en tus documentos históricos:{chr(10)}{chr(10)}{res_hist}{chr(10)}{chr(10)}¿Te sirve de base para redactar el nuevo?", "Centro de Conocimiento")
            else:
                return ("Revisé tus carpetas pero no encontré un documento que coincida exactamente. ¿Ya escaneaste la carpeta en Ajustes?", "Centro de Conocimiento")
        except Exception as e:
            return (f"Error al leer la memoria: {e}", "Centro de Conocimiento")

    # 4. Flujo normal (Conteos generales, grupos, etc.)
    ctx=contexto(C,grupos);r=resumen(ctx)
'''
# Reemplazar el enrutador
txt = re.sub(r'def responder\(pregunta,C,grupos\):.*?ctx=contexto\(C,grupos\);r=resumen\(ctx\)', enrutador, txt, flags=re.DOTALL)

p_consultas.write_text(txt, encoding="utf-8")
print("✅ Enrutador blindado: Alumnos > Precios > Oficios > General.")

print("\n¡TODO LISTO! Reinicia ATRIO.")
