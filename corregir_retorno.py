from pathlib import Path
import re

print("=== CORRIGIENDO EL VALOR DE RETORNO (3 ELEMENTOS) ===")

contenido_consultas = '''# -*- coding: utf-8 -*-
from pathlib import Path
import re
import unicodedata
import json
import centro as C

def normal(s):
    s = unicodedata.normalize('NFKD', str(s or '').strip())
    return re.sub(r'\\s+', ' ', ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower())

def buscar_en_oferta_pdf(pregunta):
    ruta = Path("datos/recursos/OFERTA_EDUCATIVA.txt")
    if not ruta.exists(): 
        return "El archivo de Oferta Educativa no está cargado en el sistema."
    
    try:
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return "No pude leer el archivo de Oferta Educativa."
        
    lineas = texto.split(chr(10))
    palabras = [p for p in re.findall(r'[A-Za-z]{4,}', pregunta) if normal(p) not in ("cuanto", "cuesta", "precio", "curso", "costo")]
    
    if not palabras: 
        return "Dime el nombre del curso y buscaré su precio."
        
    termino = normal(palabras[0])
    for i, linea in enumerate(lineas):
        if termino in normal(linea):
            return "Encontré esto en la oferta educativa:" + chr(10) + chr(10) + chr(10).join(lineas[max(0, i-2):i+5])
            
    return f"No encontré el curso '{termino}' en la oferta educativa."

def consultar_alumnos_sisae(pregunta):
    ruta = C.RES / "SISAE.zip"
    if not ruta.exists(): 
        return "No hay un corte SISAE cargado."
        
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
    ruta = C.DATA / "memoria_carpetas.json"
    if not ruta.exists(): 
        return "La memoria de carpetas está vacía. Ve a Ajustes y dale a escanear."
        
    try:
        texto_json = ruta.read_text(encoding="utf-8", errors="ignore")
        if not texto_json.strip():
            return "La memoria está vacía (el archivo no tiene contenido)."
        memoria = json.loads(texto_json)
    except Exception:
        return "La memoria de carpetas tiene un formato dañado. Vuelve a escanear en Ajustes."
        
    stop = ("busca", "oficio", "carpeta", "documento", "pat", "memoria", "ejemplo", "dame", "para", "hacer", "el", "del", "los", "las")
    palabras = [p for p in re.findall(r'[A-Za-z]{3,}', pregunta) if normal(p) not in stop]
    
    if not palabras: 
        return "Dime qué palabra clave busco en tus carpetas (ej. SISAE, PAT, oficio)."
        
    mejores = []
    for archivo, contenido in memoria.items():
        score = sum(1 for p in palabras if p.lower() in str(contenido).lower())
        if score > 0: 
            mejores.append((score, archivo, str(contenido)))
            
    mejores.sort(key=lambda x: x[0], reverse=True)
    if mejores:
        return f"Basado en tu archivo '{mejores[0][1]}':" + chr(10) + chr(10) + mejores[0][2][:2000] + "..."
        
    return "Revisé la memoria, pero no encontré un documento que coincida."

def responder(pregunta,C,grupos):
    q = normal(pregunta)
    
    # 1. Precios
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta")):
        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa (PDF)", {})
        
    # 2. Alumnos
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "alan", "baruch")):
        return (consultar_alumnos_sisae(pregunta), "SISAE · Búsqueda", {})
        
    # 3. Oficios
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "memoria")):
        return (buscar_memoria(pregunta), "Centro de Conocimiento", {})
        
    return None
'''
Path("atrio_consultas_1012141.py").write_text(contenido_consultas, encoding="utf-8")
print("✅ atrio_consultas_1012141.py corregido (retorna 3 valores).")

# Revisar el asistente para asegurar que no haya inyecciones dobles
p_asistente = Path("asistente_atrio_101214.py")
txt_asistente = p_asistente.read_text(encoding="utf-8")

# Quitar cualquier bloque de IDX.buscar_en_memoria que haya quedado suelto
patron_idx = r'contexto_historico = IDX\.buscar_en_memoria\(pregunta\).*?return \(f"Basado en tus archivos históricos.*?"Centro de Conocimiento Histórico"\)'
txt_asistente = re.sub(patron_idx, "", txt_asistente, flags=re.DOTALL)

# Asegurar que consulta_local tenga el try/except
txt_asistente = re.sub(
    r'def consulta_local\(pregunta, grupos, C, hoy=None\):.*?return consulta_local_basica\(pregunta,grupos,C,hoy\)',
    '''def consulta_local(pregunta, grupos, C, hoy=None):
    try:
        import atrio_consultas_1012141 as REG
        respuesta=REG.responder(pregunta,C,grupos)
        if respuesta is not None:return respuesta
    except Exception as e:
        print(f"Error en consulta local: {e}")
    return consulta_local_basica(pregunta,grupos,C,hoy)''',
    txt_asistente, flags=re.DOTALL
)

p_asistente.write_text(txt_asistente, encoding="utf-8")
print("✅ asistente_atrio_101214.py limpiado.")

print("\n¡TODO LISTO! Reinicia ATRIO.")
