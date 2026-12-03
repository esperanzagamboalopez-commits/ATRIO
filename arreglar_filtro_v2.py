from pathlib import Path

print("=== REEMPLAZANDO LA FUNCIÓN DE BÚSQUEDA (SIN RE.SUB) ===")

p = Path("atrio_consultas_1012141.py")
txt = p.read_text(encoding="utf-8")

start_marker = "def buscar_en_oferta_pdf(pregunta):"
end_marker = "\ndef "

start_idx = txt.find(start_marker)
if start_idx != -1:
    # Buscar el siguiente 'def ' para saber dónde termina esta función
    end_idx = txt.find(end_marker, start_idx + len(start_marker))
    
    if end_idx == -1:
        end_idx = len(txt) # Si es la última función del archivo

    nueva_funcion = '''def buscar_en_oferta_pdf(pregunta):
    import json
    from pathlib import Path
    import re
    import unicodedata
    
    def normal(t):
        t = unicodedata.normalize('NFKD', str(t).lower())
        return ''.join(c for c in t if not unicodedata.combining(c))
        
    ruta = Path("datos/recursos/OFERTA_EDUCATIVA.json")
    if not ruta.exists(): 
        return "La base de datos de la oferta educativa (JSON) no está cargada."
        
    try:
        cursos = json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return "Error al leer el archivo JSON de la oferta educativa."
        
    q = normal(pregunta)
    
    # Extraer números de la pregunta para los filtros
    numeros = re.findall(r'[0-9]+', q)
    
    # 1. Filtrar "menos de" o "menor a"
    if "menos de" in q or "menor a" in q or "barato" in q:
        if numeros:
            limite = float(numeros[0])
            resultados = [c for c in cursos if float(c["Costo"]) < limite]
            if not resultados: return f"No hay cursos con costo menor a ${limite:,.2f}."
            unicos = {c["Curso"]: c["Costo"] for c in resultados}
            lista = [f"- {k} (${v:,.2f})" for k, v in unicos.items()]
            return f"Cursos con costo menor a ${limite:,.2f}:" + chr(10) + chr(10).join(lista[:15])
        return "Dime el monto máximo y buscaré los cursos (ej. menos de 600)."

    # 2. Filtrar "mas de" o "mayor a"
    if "mas de" in q or "mayor a" in q or "caro" in q:
        if numeros:
            limite = float(numeros[0])
            resultados = [c for c in cursos if float(c["Costo"]) > limite]
            if not resultados: return f"No hay cursos con costo mayor a ${limite:,.2f}."
            unicos = {c["Curso"]: c["Costo"] for c in resultados}
            lista = [f"- {k} (${v:,.2f})" for k, v in unicos.items()]
            return f"Cursos con costo mayor a ${limite:,.2f}:" + chr(10) + chr(10).join(lista[:15])
            
    # 3. Filtrar "entre" X y Y
    if "entre" in q and len(numeros) >= 2:
        min_c, max_c = float(numeros[0]), float(numeros[1])
        resultados = [c for c in cursos if min_c <= float(c["Costo"]) <= max_c]
        if not resultados: return f"No hay cursos entre ${min_c:,.2f} y ${max_c:,.2f}."
        unicos = {c["Curso"]: c["Costo"] for c in resultados}
        lista = [f"- {k} (${v:,.2f})" for k, v in unicos.items()]
        return f"Cursos entre ${min_c:,.2f} y ${max_c:,.2f}:" + chr(10) + chr(10).join(lista[:15])

    # 4. Búsqueda por nombre
    stop = {"cuanto", "cuesta", "precio", "costo", "vale", "curso", "del", "los", "las", "para", "por", "que", "cual", "es", "el", "de"}
    palabras = [normal(p) for p in re.findall(r'[A-Za-záéíóúñ]{3,}', pregunta) if normal(p) not in stop]
    
    if not palabras:
        return "Dime el nombre del curso y buscaré su precio."
        
    termino = " ".join(palabras)
    
    for c in cursos:
        if termino in normal(c["Curso"]):
            return f"Curso: {c['Curso']}" + chr(10) + f"Costo: ${c['Costo']:,.2f}" + chr(10) + f"Especialidad: {c['Especialidad']}" + chr(10) + f"Horas: {c['Horas']}" + chr(10) + f"Inicio: {c['Inicio']}"
            
    for c in cursos:
        if all(p in normal(c["Curso"]) for p in palabras):
            return f"Curso: {c['Curso']}" + chr(10) + f"Costo: ${c['Costo']:,.2f}" + chr(10) + f"Especialidad: {c['Especialidad']}" + chr(10) + f"Horas: {c['Horas']}" + chr(10) + f"Inicio: {c['Inicio']}"
            
    coincidencias = [c for c in cursos if any(p in normal(c["Curso"]) for p in palabras)]
    if coincidencias:
        res = []
        for c in coincidencias[:4]:
            res.append(f"- {c['Curso']} (${c['Costo']:,.2f})")
        return "Encontré varias coincidencias. ¿A cuál te refieres?" + chr(10) + chr(10).join(res)
        
    return f"No encontré el curso '{termino}' en la oferta educativa."
'''

    # Reemplazar la función
    txt = txt[:start_idx] + nueva_funcion + "\n" + txt[end_idx:]
    p.write_text(txt, encoding="utf-8")
    print("✅ Función de búsqueda reemplazada con éxito (sin errores de escape).")
else:
    print("❌ No se encontró la función en el archivo.")
