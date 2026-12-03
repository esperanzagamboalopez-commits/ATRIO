# -*- coding: utf-8 -*-
from pathlib import Path
import re
import unicodedata
import json
import centro as C

def normal(s):
    s = unicodedata.normalize('NFKD', str(s or '').strip())
    return re.sub(r'\s+', ' ', ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower())

def buscar_en_oferta_pdf(pregunta):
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


def consultar_alumnos_sisae(pregunta):
    ruta = C.RES / "SISAE.zip"
    if not ruta.exists(): return "No hay un corte SISAE cargado."
    try:
        tablas = C.sisae_bytes(ruta.read_bytes())
        inscripciones = tablas["INSCRIPCION.DBF"]
        q = normal(pregunta)
        if "discapacidad" in q:
            count = sum(1 for i in inscripciones if "DISCAPACIDAD" in str(i).upper() or "DISC" in str(i).upper())
            return f"He encontrado {count} alumnos con discapacidad en el corte."
        stop = ("busca", "alumno", "dime", "numero", "control", "alumnos", "por", "favor", "quien", "es", "el", "buscar", "nombre")
        palabras = [p for p in re.findall(r'[A-Za-z]{3,}', pregunta) if normal(p) not in stop]
        if palabras:
            encontrados = []
            for i in inscripciones:
                nombre_completo = f"{i.get('NOMBRE','')} {i.get('A_PATERNO','')} {i.get('A_MATERNO','')}".upper()
                if any(p.upper() in nombre_completo for p in palabras):
                    encontrados.append(i)
            if encontrados:
                resultados = [f"- {e.get('NOMBRE')} {e.get('A_PATERNO')} {e.get('A_MATERNO')} (Control: {e.get('ID_ALUMNO')})" for e in encontrados[:5]]
                return f"Encontré {len(encontrados)} coincidencia(s):" + chr(10) + chr(10).join(resultados)
            return f"No encontré alumnos que coincidan con '{' '.join(palabras)}'."
        return "Puedo consultar alumnos específicos o contar discapacidades."
    except Exception as e:
        return f"Error al leer SISAE: {e}"

def buscar_memoria(pregunta):
    """Busca documentos históricos. JSON ausente, vacío o inválido no debe derribar el chat."""
    ruta = Path(C.DATA) / "memoria_carpetas.json"
    if not ruta.is_file():
        return "La memoria de carpetas está vacía. Ve a Ajustes y escanea la carpeta documental."
    try:
        texto_json = ruta.read_text(encoding="utf-8-sig")
        if not texto_json.strip():
            return "La memoria está vacía (el archivo no tiene contenido)."
        memoria = json.loads(texto_json)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        return f"No pude leer memoria_carpetas.json ({type(exc).__name__}). Vuelve a escanear desde Ajustes."

    if not isinstance(memoria, dict):
        return "La memoria existe, pero su estructura no es un catálogo de documentos. Vuelve a escanear desde Ajustes."

    stop = {"busca", "oficio", "carpeta", "documento", "pat", "memoria", "ejemplo", "dame", "para", "hacer", "el", "del", "los", "las", "que", "de"}
    palabras = [normal(p) for p in re.findall(r"[^\W\d_]{3,}", str(pregunta), flags=re.UNICODE)]
    palabras = [p for p in palabras if p and p not in stop]
    if not palabras:
        return "Dime qué palabra clave busco en tus carpetas (por ejemplo: SISAE, PAT u oficio)."

    mejores = []
    for archivo, contenido in memoria.items():
        texto = str(contenido or "")
        contenido_norm = normal(texto)
        score = sum(1 for palabra in palabras if palabra in contenido_norm or palabra in normal(archivo))
        if score:
            mejores.append((score, str(archivo), texto))
    mejores.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if mejores:
        return f"Basado en tu archivo '{mejores[0][1]}':\n\n{mejores[0][2][:2000]}"
    return "Revisé la memoria, pero no encontré un documento que coincida."




def responder(pregunta, C, grupos=None):
    """Enrutador local. Siempre devuelve (respuesta, fuente, estado) o None."""
    q = normal(pregunta)
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta", "soldadura", "electricidad", "informatica")):
        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa · OFERTA_EDUCATIVA.txt", {})
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "matricula", "inscrito", "alan", "baruch")):
        return (consultar_alumnos_sisae(pregunta), "SISAE · INSCRIPCION.DBF", {})
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "subdireccion", "memoria", "ejemplo", "sisae")):
        return (buscar_memoria(pregunta), "Centro de Conocimiento · memoria_carpetas.json", {})
    return None
