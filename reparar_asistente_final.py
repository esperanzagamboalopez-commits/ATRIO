from pathlib import Path
import re

print("=== REPARANDO ERROR DE INDENTACIÓN Y MEJORANDO EL ASISTENTE ===")

p = Path("atrio_consultas_1012141.py")
if p.exists():
    txt = p.read_text(encoding="utf-8")
    
    # 1. Arreglar la función del PDF (limpiar el error de sintaxis)
    nueva_funcion_pdf = '''
def buscar_en_oferta_pdf(pregunta):
    from pathlib import Path
    import re
    ruta = Path("datos/recursos/OFERTA_EDUCATIVA.txt")
    if not ruta.exists():
        return "El archivo de Oferta Educativa no se ha procesado."
    
    texto = ruta.read_text(encoding="utf-8")
    
    if any(k in pregunta.lower() for k in ("costo", "precio", "cuanto", "cuánto", "vale", "cuesta")):
        # Filtrar palabras comunes para encontrar el nombre del curso
        stop_words = {"cuanto", "cuesta", "precio", "curso", "costo", "vale", "saber", "quiero", "dime", "del", "los", "las"}
        palabras = [p for p in re.findall(r'[A-Za-z]{3,}', pregunta) if p.lower() not in stop_words]
        
        if palabras:
            termino = palabras[0].lower()
            lineas = texto.split(chr(10))
            for i, linea in enumerate(lineas):
                if termino in linea.lower():
                    contexto = chr(10).join(lineas[max(0, i-2):i+5])
                    return f"Encontré esto en la oferta educativa sobre '{termino}':{chr(10)}{chr(10)}{contexto}"
            return f"No encontré el curso '{termino}' en el PDF de oferta educativa."
        else:
            return f"No especificaste qué curso. Aquí hay un fragmento de la oferta:{chr(10)}{chr(10)}{texto[:1000]}..."
            
    return "Tengo cargada la oferta educativa. Puedes preguntarme por costos de un curso específico."
'''
    # Reemplazar toda la función del PDF
    txt = re.sub(r'def buscar_en_oferta_pdf.*?(?=def |\Z)', nueva_funcion_pdf + "\n\n", txt, flags=re.DOTALL)

    # 2. Mejorar la búsqueda de alumnos (para que sí devuelva el número de control)
    nueva_funcion_alumnos = '''
def consultar_alumnos_sisae(pregunta, C):
    import centro as C_mod
    from pathlib import Path
    import re
    ruta = C_mod.RES / "SISAE.zip"
    if not ruta.exists(): return "No hay un corte SISAE cargado."
    try:
        tablas = C_mod.sisae_bytes(ruta.read_bytes())
        inscripciones = tablas["INSCRIPCION.DBF"]
        
        if "discapacidad" in pregunta.lower():
            count = sum(1 for i in inscripciones if "DISCAPACIDAD" in str(i).upper() or "DISC" in str(i).upper())
            return f"He encontrado {count} alumnos con discapacidad en el corte." if count > 0 else "No se encontraron registros de discapacidad."
            
        # Buscar alumno
        stop_words = {"busca", "alumno", "dime", "numero", "control", "alumnos", "por", "favor", "quien", "es", "el", "buscar", "nombre"}
        palabras = [p for p in re.findall(r'[A-Za-z]{3,}', pregunta) if p.lower() not in stop_words]
        
        if palabras:
            encontrados = []
            for i in inscripciones:
                nombre_completo = f"{i.get('NOMBRE','')} {i.get('A_PATERNO','')} {i.get('A_MATERNO','')}".upper()
                # Si al menos una palabra (como "Alan" o "Baruch") está en el nombre
                if any(p.upper() in nombre_completo for p in palabras):
                    encontrados.append(i)
                    
            if encontrados:
                resultados = []
                for e in encontrados[:5]:
                    resultados.append(f"- {e.get('NOMBRE')} {e.get('A_PATERNO')} {e.get('A_MATERNO')} (Control: {e.get('ID_ALUMNO')})")
                return f"Encontré {len(encontrados)} coincidencia(s):{chr(10)}" + chr(10).join(resultados)
            return f"No encontré alumnos que coincidan con '{' '.join(palabras)}'."
            
        return "Puedo consultar alumnos específicos."
    except Exception as e:
        return f"Error al leer SISAE: {e}"
'''
    # Si la función de alumnos no estaba, la agregamos. Si estaba, la reemplazamos.
    if "def consultar_alumnos_sisae" in txt:
        txt = re.sub(r'def consultar_alumnos_sisae.*?(?=def |\Z)', nueva_funcion_alumnos + "\n\n", txt, flags=re.DOTALL)
    else:
        txt += "\n\n" + nueva_funcion_alumnos

    # 3. Revisar el enrutador para que use la función de alumnos
    if 'return (consultar_alumnos_sisae(pregunta, C), "SISAE · Búsqueda profunda")' not in txt:
        txt = txt.replace(
            'if cuantos and any(k in q for k in (\'curso\',\'grupo\',\'programacion\',\'docente\',\'especialidad\',\'extension\',\'repositorio\',\'regular\')):',
            'if any(k in q for k in ("alumno", "discapacidad", "inscrito", "estudiante", "control", "nombre")):\n        return (consultar_alumnos_sisae(pregunta, C), "SISAE · Búsqueda profunda")\n    if cuantos and any(k in q for k in (\'curso\',\'grupo\',\'programacion\',\'docente\',\'especialidad\',\'extension\',\'repositorio\',\'regular\')):'
        )

    p.write_text(txt, encoding="utf-8")
    print("✅ Archivo atrio_consultas_1012141.py reparado (PDF y Alumnos).")

print("\n¡TODO LISTO! Reinicia ATRIO.")
