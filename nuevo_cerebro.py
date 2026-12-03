from pathlib import Path
import re

print("=== CREANDO EL NUEVO CEREBRO DEL ASISTENTE (A PRUEBA DE FALLOS) ===")

contenido_inteligente = '''# -*- coding: utf-8 -*-
from pathlib import Path
import json
import re
import unicodedata
import centro as C

def _normalizar(t):
    t = unicodedata.normalize('NFKD', str(t).lower())
    return ''.join(c for c in t if not unicodedata.combining(c))

def buscar_precio(pregunta):
    ruta = Path("datos/recursos/OFERTA_EDUCATIVA.txt")
    if not ruta.exists(): return "El archivo de Oferta Educativa (PDF) no está cargado en el sistema."
    
    texto = ruta.read_text(encoding="utf-8")
    lineas = texto.split(chr(10))
    
    stop = {"cuanto", "cuesta", "precio", "costo", "vale", "curso", "del", "los", "las", "para", "por", "que"}
    palabras = [p for p in re.findall(r'[A-Za-záéíóúñ]{4,}', pregunta) if _normalizar(p) not in stop]
    
    if not palabras:
        return "Dime el nombre del curso y buscaré su precio en la oferta."
        
    termino_buscado = _normalizar(palabras[0])
    
    for i, linea in enumerate(lineas):
        if termino_buscado in _normalizar(linea):
            contexto = chr(10).join(lineas[max(0, i-3):i+4])
            return f"Encontré esto en tu Oferta Educativa para '{palabras[0]}':{chr(10)}{chr(10)}{contexto}"
            
    return f"Encontré tu archivo de oferta, pero no la palabra '{palabras[0]}'. Revisa si el curso se llama distinto."

def buscar_alumno(pregunta, grupos=None):
    ruta = C.RES / "SISAE.zip"
    if not ruta.exists(): return "No hay un corte SISAE cargado."
    
    try:
        tablas = C.sisae_bytes(ruta.read_bytes())
        inscripciones = tablas["INSCRIPCION.DBF"]
        
        if "discapacidad" in _normalizar(pregunta):
            count = sum(1 for i in inscripciones if "DISCAPACIDAD" in str(i).upper() or "DISC" in str(i).upper())
            return f"He encontrado {count} alumnos con discapacidad en el corte SISAE." if count > 0 else "No se encontraron registros explícitos de discapacidad."
            
        stop = {"busca", "alumno", "dime", "numero", "control", "alumnos", "por", "favor", "quien", "es", "el", "buscar", "nombre", "cuantos", "hay"}
        palabras = [p for p in re.findall(r'[A-Za-záéíóúñ]{3,}', pregunta) if _normalizar(p) not in stop]
        
        if palabras:
            encontrados = []
            for i in inscripciones:
                nombre_completo = f"{i.get('NOMBRE','')} {i.get('A_PATERNO','')} {i.get('A_MATERNO','')}".upper()
                if any(p.upper() in nombre_completo for p in palabras):
                    encontrados.append(i)
                    
            if encontrados:
                resultados = []
                for e in encontrados[:5]:
                    resultados.append(f"- {e.get('NOMBRE')} {e.get('A_PATERNO')} {e.get('A_MATERNO')} (Control: {e.get('ID_ALUMNO')})")
                return f"Encontré {len(encontrados)} coincidencia(s) en SISAE:{chr(10)}" + chr(10).join(resultados)
            return f"No encontré alumnos que coincidan con '{' '.join(palabras)}'."
            
        return "Puedo consultar alumnos específicos o contar discapacidades. ¿Qué deseas saber?"
    except Exception as e:
        return f"Error al leer SISAE: {e}"

def buscar_memoria(pregunta):
    ruta = C.DATA / "memoria_carpetas.json"
    if not ruta.exists(): return "La memoria de carpetas está vacía. Ve a Ajustes y escanea tus documentos."
    
    try:
        memoria = json.loads(ruta.read_text(encoding="utf-8"))
        stop = {"busca", "oficio", "carpeta", "documento", "pat", "memoria", "ejemplo", "dame", "para", "hacer", "el", "del", "los", "las"}
        palabras = [p.lower() for p in re.findall(r'[A-Za-záéíóúñ]{3,}', pregunta.lower()) if p.lower() not in stop]
        
        if not palabras: return "Dime qué palabra clave busco en tus carpetas (ej. SISAE, PAT, oficio)."
        
        mejores = []
        for archivo, texto in memoria.items():
            score = sum(1 for p in palabras if p in texto.lower())
            score += sum(2 for p in palabras if p in archivo.lower())
            if score > 0:
                mejores.append((score, archivo, texto))
                
        mejores.sort(key=lambda x: x[0], reverse=True)
        
        if mejores:
            top = mejores[0]
            return f"Basado en tu archivo '{top[1]}':{chr(10)}{chr(10)}{top[2][:2000]}..."
        return "Revisé la memoria, pero no encontré un documento que coincida exactamente."
    except Exception as e:
        return f"Error al leer la memoria: {e}"
'''

Path("consultas_inteligentes.py").write_text(contenido_inteligente, encoding="utf-8")
print("✅ Archivo consultas_inteligentes.py creado.")

print("\n=== CONECTANDO EL NUEVO CEREBRO AL ASISTENTE ===")
p_asistente = Path("asistente_atrio_101214.py")
txt = p_asistente.read_text(encoding="utf-8")

# Inyectar el enrutador al inicio de responder_local
enrutador = '''
def responder_local(pregunta, C, memoria):
    import consultas_inteligentes as CI
    q = _normalizar(pregunta)
    
    # PRIORIDAD 1: Precios
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta", "soldadura", "electricidad", "informatica")):
        return (CI.buscar_precio(pregunta), "Oferta Educativa (PDF)")
        
    # PRIORIDAD 2: Alumnos / SISAE
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "matricula", "inscrito", "alan", "baruch")):
        return (CI.buscar_alumno(pregunta), "SISAE · Búsqueda específica")
        
    # PRIORIDAD 3: Oficios / Memoria
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "subdireccion", "memoria", "ejemplo")):
        return (CI.buscar_memoria(pregunta), "Centro de Conocimiento")

    # Fallback al código original
    from atrio_ia_101217.puente import responder_primero
    primera_respuesta = responder_primero(pregunta, C, memoria)
    if primera_respuesta is not None:
        return primera_respuesta
    # ... (el resto del código original sigue abajo)
'''
# Reemplazar la definición original de responder_local
txt = re.sub(r'def responder_local\(pregunta, C, memoria\):.*?primera_respuesta = responder_primero\(pregunta, C, memoria\)', enrutador, txt, flags=re.DOTALL)

p_asistente.write_text(txt, encoding="utf-8")
print("✅ Asistente enrutado al nuevo cerebro.")
print("\n¡TODO LISTO! Reinicia ATRIO.")
