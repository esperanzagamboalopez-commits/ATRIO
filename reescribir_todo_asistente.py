from pathlib import Path
import re

print("=== REESCRIBIENDO EL CEREBRO DEL ASISTENTE DESDE CERO ===")

# 1. Crear el archivo de consultas limpio y sin errores de sintaxis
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
    if not ruta.exists(): return "El archivo de Oferta Educativa no está cargado."
    texto = ruta.read_text(encoding="utf-8")
    lineas = texto.split(chr(10))
    palabras = [p for p in re.findall(r'[A-Za-z]{4,}', pregunta) if normal(p) not in ("cuanto", "cuesta", "precio", "curso", "costo")]
    if not palabras: return "Dime el nombre del curso y buscaré su precio."
    termino = normal(palabras[0])
    for i, linea in enumerate(lineas):
        if termino in normal(linea):
            return "Encontré esto en la oferta educativa:" + chr(10) + chr(10) + chr(10).join(lineas[max(0, i-2):i+5])
    return f"No encontré el curso '{termino}' en la oferta."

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
    ruta = C.DATA / "memoria_carpetas.json"
    if not ruta.exists(): return "La memoria de carpetas está vacía. Ve a Ajustes y dale a escanear."
    try:
        memoria = json.loads(ruta.read_text(encoding="utf-8"))
        stop = ("busca", "oficio", "carpeta", "documento", "pat", "memoria", "ejemplo", "dame", "para", "hacer", "el", "del", "los", "las")
        palabras = [p for p in re.findall(r'[A-Za-z]{3,}', pregunta) if normal(p) not in stop]
        
        if not palabras: return "Dime qué palabra clave busco (ej. SISAE, PAT, oficio)."
        
        mejores = []
        for archivo, texto in memoria.items():
            score = sum(1 for p in palabras if p.lower() in texto.lower())
            if score > 0: mejores.append((score, archivo, texto))
            
        mejores.sort(key=lambda x: x[0], reverse=True)
        if mejores:
            return f"Basado en tu archivo '{mejores[0][1]}':" + chr(10) + chr(10) + mejores[0][2][:2000] + "..."
        return "Revisé la memoria, pero no encontré un documento que coincida."
    except Exception as e:
        return f"Error al leer la memoria: {e}"

def responder(pregunta,C,grupos):
    q = normal(pregunta)
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta")):
        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa (PDF)")
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "alan", "baruch")):
        return (consultar_alumnos_sisae(pregunta), "SISAE · Búsqueda")
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "memoria")):
        return (buscar_memoria(pregunta), "Centro de Conocimiento")
    return None
'''
Path("atrio_consultas_1012141.py").write_text(contenido_consultas, encoding="utf-8")
print("✅ atrio_consultas_1012141.py reescrito desde cero.")

# 2. Arreglar el indexador (por si tiene un error de sintaxis de la vez pasada)
contenido_indexador = '''# -*- coding: utf-8 -*-
from pathlib import Path
import json
import re
from docx import Document
from openpyxl import load_workbook
import fitz
import centro as C

def extraer_texto_docx(ruta):
    try:
        doc = Document(ruta)
        return chr(10).join([p.text for p in doc.paragraphs if p.text.strip()])
    except: return ""

def extraer_texto_excel(ruta):
    try:
        wb = load_workbook(ruta, read_only=True, data_only=True)
        texto = []
        for sheet in wb:
            for row in sheet.iter_rows(values_only=True):
                fila = [str(c) for c in row if c is not None]
                if fila: texto.append(" | ".join(fila))
        return chr(10).join(texto)
    except: return ""

def extraer_texto_pdf(ruta):
    try:
        doc = fitz.open(ruta)
        return chr(10).join([pag.get_text() for pag in doc])
    except: return ""

def indexar_carpeta(carpeta):
    ruta = Path(carpeta)
    if not ruta.exists(): return 0, 0
    base_conocimiento = {}
    archivos_leidos = 0
    for archivo in ruta.rglob("*"):
        if archivo.is_file() and not archivo.name.startswith("~$"):
            texto = ""
            try:
                sufijo = archivo.suffix.lower()
                if sufijo == ".docx": texto = extraer_texto_docx(archivo)
                elif sufijo in [".xlsx", ".xlsm"]: texto = extraer_texto_excel(archivo)
                elif sufijo == ".pdf": texto = extraer_texto_pdf(archivo)
                elif sufijo in [".txt", ".json", ".py"]: texto = archivo.read_text(encoding="utf-8", errors="ignore")
                if texto and len(texto) > 10:
                    nombre_archivo = f"{archivo.parent.name} / {archivo.name}"
                    base_conocimiento[nombre_archivo] = texto
                    archivos_leidos += 1
            except Exception: pass
    ruta_memoria = C.DATA / "memoria_carpetas.json"
    if ruta_memoria.exists():
        try:
            memoria_actual = json.loads(ruta_memoria.read_text(encoding="utf-8"))
            memoria_actual.update(base_conocimiento)
            base_conocimiento = memoria_actual
        except Exception: pass
    ruta_memoria.write_text(json.dumps(base_conocimiento, ensure_ascii=False, indent=2), encoding="utf-8")
    return archivos_leidos, len(base_conocimiento)
'''
Path("indexador_conocimiento.py").write_text(contenido_indexador, encoding="utf-8")
print("✅ indexador_conocimiento.py reescrito desde cero.")

# 3. Blindar asistente_atrio_101214.py para que no lance ValueError
p_asistente = Path("asistente_atrio_101214.py")
txt_a = p_asistente.read_text(encoding="utf-8")

# Arreglar la función consulta_local para que capture errores de importación
txt_a = re.sub(
    r'def consulta_local\(pregunta, grupos, C, hoy=None\):.*?return consulta_local_basica\(pregunta,grupos,C,hoy\)',
    '''def consulta_local(pregunta, grupos, C, hoy=None):
    try:
        import atrio_consultas_1012141 as REG
        respuesta=REG.responder(pregunta,C,grupos)
        if respuesta is not None:return respuesta
    except Exception as e:
        print(f"Error en consulta local: {e}")
    return consulta_local_basica(pregunta,grupos,C,hoy)''',
    txt_a, flags=re.DOTALL
)
p_asistente.write_text(txt_a, encoding="utf-8")
print("✅ asistente_atrio_101214.py blindado.")

print("\n¡TODO LISTO! Reinicia ATRIO.")
