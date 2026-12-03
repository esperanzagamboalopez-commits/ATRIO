from pathlib import Path

print("=== REESCRIBIENDO EL INDEXADOR (A PRUEBA DE ERRORES) ===")

contenido = '''# -*- coding: utf-8 -*-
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
                if sufijo == ".docx":
                    texto = extraer_texto_docx(archivo)
                elif sufijo in [".xlsx", ".xlsm"]:
                    texto = extraer_texto_excel(archivo)
                elif sufijo == ".pdf":
                    texto = extraer_texto_pdf(archivo)
                elif sufijo in [".txt", ".json", ".py"]:
                    texto = archivo.read_text(encoding="utf-8", errors="ignore")
                
                if texto and len(texto) > 10:
                    nombre_archivo = f"{archivo.parent.name} / {archivo.name}"
                    base_conocimiento[nombre_archivo] = texto
                    archivos_leidos += 1
            except Exception:
                pass
                
    ruta_memoria = C.DATA / "memoria_carpetas.json"
    if ruta_memoria.exists():
        try:
            memoria_actual = json.loads(ruta_memoria.read_text(encoding="utf-8"))
            memoria_actual.update(base_conocimiento)
            base_conocimiento = memoria_actual
        except Exception:
            pass
            
    ruta_memoria.write_text(json.dumps(base_conocimiento, ensure_ascii=False, indent=2), encoding="utf-8")
    return archivos_leidos, len(base_conocimiento)

def buscar_en_memoria(pregunta):
    ruta_memoria = C.DATA / "memoria_carpetas.json"
    if not ruta_memoria.exists(): return None
    try:
        memoria = json.loads(ruta_memoria.read_text(encoding="utf-8"))
        palabras = [p.lower() for p in re.findall(r'[a-záéíóúñ]{3,}', pregunta.lower())]
        stop_words = {"que", "con", "para", "por", "los", "las", "del", "una", "uno", "hacer", "como", "quiero", "tengo"}
        palabras = [p for p in palabras if p not in stop_words]
        
        mejores_coincidencias = []
        
        for archivo, texto in memoria.items():
            score = sum(1 for p in palabras if p in texto.lower())
            score += sum(2 for p in palabras if p in archivo.lower())
            
            if score > 0:
                mejores_coincidencias.append((score, archivo, texto))
                
        mejores_coincidencias.sort(key=lambda x: x[0], reverse=True)
        
        if mejores_coincidencias:
            top = mejores_coincidencias[0]
            return f"Basado en tu archivo histórico '{top[1]}':{chr(10)}{chr(10)}{top[2][:2000]}..."
        return None
    except Exception:
        return None
'''
Path("indexador_conocimiento.py").write_text(contenido, encoding="utf-8")
print("✅ indexador_conocimiento.py reparado con éxito.")
