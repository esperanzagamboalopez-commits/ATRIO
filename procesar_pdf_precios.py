from pathlib import Path
import fitz
import re

print("=== 1. EXTRAYENDO TEXTO DEL PDF (BÚSQUEDA INTELIGENTE) ===")
carpeta_recursos = Path("datos/recursos")

# Buscar cualquier archivo que termine en .pdf
archivos_pdf = list(carpeta_recursos.glob("*.pdf"))

if not archivos_pdf:
    print("❌ ERROR: No se encontró NINGÚN archivo PDF en la carpeta datos/recursos/")
    print("Verifica que el archivo que guardaste realmente sea un PDF válido.")
    exit(1)

# Tomamos el primer PDF que encuentre (asumimos que es el de la oferta)
ruta_pdf = archivos_pdf[0]
print(f"📄 Se encontró el archivo real: '{ruta_pdf.name}'")

ruta_txt = carpeta_recursos / "OFERTA_EDUCATIVA.txt"

try:
    doc = fitz.open(ruta_pdf)
    texto_completo = ""
    for pagina in doc:
        texto_completo += pagina.get_text() + "\n"
    doc.close()
    
    ruta_txt.write_text(texto_completo, encoding="utf-8")
    print(f"✅ Texto extraído con éxito. Se guardaron {len(texto_completo)} caracteres.")
except Exception as e:
    print(f"❌ Error al leer el PDF (¿Seguro que es un PDF real y no una foto o un archivo de texto renombrado?): {e}")
    exit(1)

print("\n=== 2. ACTUALIZANDO EL ASISTENTE PARA LEER EL PDF ===")
p_consultas = Path("atrio_consultas_1012141.py")
if p_consultas.exists():
    txt_c = p_consultas.read_text(encoding="utf-8")
    
    if "buscar_en_oferta_pdf" not in txt_c:
        nueva_funcion = """
def buscar_en_oferta_pdf(pregunta):
    from pathlib import Path
    import re
    ruta = Path("datos/recursos/OFERTA_EDUCATIVA.txt")
    if not ruta.exists():
        return "El archivo de Oferta Educativa (PDF) no se ha cargado o procesado."
    
    texto = ruta.read_text(encoding="utf-8")
    
    if any(k in pregunta.lower() for k in ("costo", "precio", "cuanto", "cuánto", "vale", "cuesta")):
        palabras = [p for p in re.findall(r'[A-Za-z]{4,}', pregunta) if p.lower() not in ("cuanto", "cuesta", "precio", "curso", "costo")]
        if palabras:
            termino = palabras[0]
            lineas = texto.split('\n')
            for i, linea in enumerate(lineas):
                if termino.lower() in linea.lower():
                    contexto = "\\n".join(lineas[i:i+6])
                    return f"Encontré esto en la oferta educativa sobre '{termino}':\\n\\n{contexto}"
            return f"No encontré el curso '{termino}' en el PDF de oferta educativa."
        else:
            return f"No especificaste qué curso. Aquí hay un fragmento de la oferta:\\n\\n{texto[:1000]}..."
            
    return "Tengo cargada la oferta educativa. Puedes preguntarme por costos o fechas de un curso específico."
"""
        txt_c = txt_c.replace("def responder(pregunta,C,grupos):", nueva_funcion + "\ndef responder(pregunta,C,grupos):")
        txt_c = txt_c.replace(
            'if cuantos and any(k in q for k in (\'curso\',\'grupo\',\'programacion\',\'docente\',\'especialidad\',\'extension\',\'repositorio\',\'regular\')):',
            'if any(k in q for k in ("oferta", "precio", "costo", "cuanto", "cuánto", "cuesta", "vale")):\n        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa (PDF)")\n    if cuantos and any(k in q for k in (\'curso\',\'grupo\',\'programacion\',\'docente\',\'especialidad\',\'extension\',\'repositorio\',\'regular\')):'
        )
        p_consultas.write_text(txt_c, encoding="utf-8")
        print("✅ Asistente actualizado para leer precios del PDF.")
    else:
        print("✅ El Asistente ya tenía la lógica para leer la Oferta Educativa.")

print("\n¡TODO LISTO! Reinicia ATRIO y pregúntale al Asistente: '¿Cuánto cuesta el curso de [Nombre del Curso]?'")
