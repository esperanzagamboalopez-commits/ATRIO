from pathlib import Path
import json
from docx import Document
from openpyxl import load_workbook
import fitz
import centro as C
import re

print("=== ACTUALIZANDO EL CEREBRO DEL ASISTENTE ===")

script_indexador = '''# -*- coding: utf-8 -*-
from pathlib import Path
import json
from docx import Document
from openpyxl import load_workbook
import fitz
import centro as C

def extraer_texto_docx(ruta):
    try:
        doc = Document(ruta)
        return "\\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    except: return ""

def extraer_texto_excel(ruta):
    try:
        wb = load_workbook(ruta, read_only=True, data_only=True)
        texto = []
        for sheet in wb:
            for row in sheet.iter_rows(values_only=True):
                fila = [str(c) for c in row if c is not None]
                if fila: texto.append(" | ".join(fila))
        return "\\n".join(texto)
    except: return ""

def extraer_texto_pdf(ruta):
    try:
        doc = fitz.open(ruta)
        return "\\n".join([pag.get_text() for pag in doc])
    except: return ""

def indexar_carpeta(carpeta):
    ruta = Path(carpeta)
    if not ruta.exists(): return 0, 0
    
    base_conocimiento = {}
    archivos_leidos = 0
    
    for archivo in ruta.rglob("*"):
        if archivo.is_file() and not archivo.name.startswith("~$"): # Ignorar archivos temporales de Word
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
                    # Guardamos la ruta relativa para que sepas de qué carpeta viene
                    nombre_archivo = f"{archivo.parent.name} / {archivo.name}"
                    base_conocimiento[nombre_archivo] = texto
                    archivos_leidos += 1
            except Exception as e:
                pass
                
    ruta_memoria = C.DATA / "memoria_carpetas.json"
    if ruta_memoria.exists():
        try:
            memoria_actual = json.loads(ruta_memoria.read_text(encoding="utf-8"))
            memoria_actual.update(base_conocimiento)
            base_conocimiento = memoria_actual
        except: pass
        
    ruta_memoria.write_text(json.dumps(base_conocimiento, ensure_ascii=False, indent=2), encoding="utf-8")
    return archivos_leidos, len(base_conocimiento)

def buscar_en_memoria(pregunta):
    ruta_memoria = C.DATA / "memoria_carpetas.json"
    if not ruta_memoria.exists(): return None
    try:
        memoria = json.loads(ruta_memoria.read_text(encoding="utf-8"))
        palabras = [p.lower() for p in re.findall(r'[a-záéíóúñ]{3,}', pregunta.lower())]
        
        # Filtrar palabras comunes
        stop_words = {"que", "con", "para", "por", "los", "las", "del", "una", "uno", "hacer", "como", "quiero", "tengo"}
        palabras = [p for p in palabras if p not in stop_words]
        
        mejores_coincidencias = []
        
        for archivo, texto in memoria.items():
            score = sum(1 for p in palabras if p in texto.lower())
            # Bonus si la palabra está en el nombre del archivo
            score += sum(2 for p in palabras if p in archivo.lower())
            
            if score > 0:
                mejores_coincidencias.append((score, archivo, texto))
                
        mejores_coincidencias.sort(key=lambda x: x[0], reverse=True)
        
        if mejores_coincidencias:
            top = mejores_coincidencias[0]
            return f"Basado en tu archivo histórico '{top[1]}':\\n\\n{top[2][:2000]}..."
        return None
    except: return None
'''
Path("indexador_conocimiento.py").write_text(script_indexador, encoding="utf-8")
print("✅ Escáner mejorado. Ahora lee carpetas anidadas y detecta mejor el contexto.")

# Modificar el Asistente para que sepa que está leyendo historial
p_asistente = Path("asistente_atrio_101214.py")
txt_a = p_asistente.read_text(encoding="utf-8")

if "Basado en tu archivo histórico" not in txt_a:
    nueva_logica = """
    # Buscar en la memoria histórica (oficios, documentos pasados)
    import indexador_conocimiento as IDX
    contexto_historico = IDX.buscar_en_memoria(pregunta)
    if contexto_historico:
        return (f"Encontré información relevante en tus documentos del ciclo escolar:\\n\\n{contexto_historico}\\n\\n¿Quieres que use este formato para redactar el nuevo documento?", "Centro de Conocimiento Histórico")
"""
    txt_a = txt_a.replace("    return responder_local(pregunta, C, contexto or {})", nueva_logica + "\n    return responder_local(pregunta, C, contexto or {})")
    p_asistente.write_text(txt_a, encoding="utf-8")
    print("✅ Asistente listo para redactar basándose en tus documentos.")

print("\n¡TODO LISTO! Reinicia ATRIO.")
