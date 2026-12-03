from pathlib import Path
import json
import re
from docx import Document
from openpyxl import load_workbook
import fitz

print("=== CREANDO EL CENTRO DE CONOCIMIENTO (LECTURA DE CARPETAS) ===")

# 1. Crear la carpeta para que el usuario guarde sus documentos
carpeta_docs = Path("datos/documentos_historicos")
carpeta_docs.mkdir(parents=True, exist_ok=True)
print(f"📁 Carpeta creada/verificada: {carpeta_docs.absolute()}")
print("👉 Coloca ahí tus oficios, excels, etc., para que la IA los lea.")

# 2. Crear el script que lee la carpeta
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
    if not ruta.exists(): return 0
    
    base_conocimiento = {}
    archivos_leidos = 0
    
    for archivo in ruta.rglob("*"):
        if archivo.is_file():
            texto = ""
            try:
                if archivo.suffix.lower() == ".docx":
                    texto = extraer_texto_docx(archivo)
                elif archivo.suffix.lower() in [".xlsx", ".xls"]:
                    texto = extraer_texto_excel(archivo)
                elif archivo.suffix.lower() == ".pdf":
                    texto = extraer_texto_pdf(archivo)
                elif archivo.suffix.lower() in [".txt", ".json"]:
                    texto = archivo.read_text(encoding="utf-8", errors="ignore")
                
                if texto and len(texto) > 10:
                    base_conocimiento[archivo.name] = texto
                    archivos_leidos += 1
            except Exception as e:
                print(f"Error leyendo {archivo.name}: {e}")
                
    # Guardar la memoria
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
        # Buscador simple por palabras clave
        palabras = [p.lower() for p in re.findall(r'[a-záéíóúñ]{4,}', pregunta.lower())]
        mejores_coincidencias = []
        
        for archivo, texto in memoria.items():
            score = sum(1 for p in palabras if p in texto.lower())
            if score > 0:
                mejores_coincidencias.append((score, archivo, texto))
                
        # Ordenar por mayor coincidencia
        mejores_coincidencias.sort(key=lambda x: x[0], reverse=True)
        
        if mejores_coincidencias:
            # Devolver el fragmento del mejor archivo
            top = mejores_coincidencias[0]
            return f"Encontré esto en tu archivo histórico '{top[1]}':\\n\\n{top[2][:1500]}..."
        return None
    except: return None
'''
Path("indexador_conocimiento.py").write_text(script_indexador, encoding="utf-8")

# 3. Integrar en el Asistente
print("\n=== INTEGRANDO EL CONOCIMIENTO EN EL ASISTENTE ===")
p_asistente = Path("asistente_atrio_101214.py")
txt_a = p_asistente.read_text(encoding="utf-8")

if "buscar_en_memoria" not in txt_a:
    nueva_logica = """
    # Buscar en la memoria histórica (oficios, documentos pasados)
    import indexador_conocimiento as IDX
    contexto_historico = IDX.buscar_en_memoria(pregunta)
    if contexto_historico:
        return (f"Basado en tus archivos históricos, encontré lo siguiente:\\n\\n{contexto_historico}\\n\\n¿Quieres que redacte un nuevo documento basándome en esto?", "Centro de Conocimiento Histórico")
"""
    # Insertar justo antes del retorno por defecto de la función de consulta local
    txt_a = txt_a.replace("    return responder_local(pregunta, C, contexto or {})", nueva_logica + "\n    return responder_local(pregunta, C, contexto or {})")
    p_asistente.write_text(txt_a, encoding="utf-8")
    print("✅ Asistente conectado a la memoria histórica.")

# 4. Crear interfaz para escanear en 'Ajustes'
p_app = Path("app.py")
txt_app = p_app.read_text(encoding="utf-8")
if "IDX.indexar_carpeta" not in txt_app:
    importacion = "import indexador_conocimiento as IDX"
    if importacion not in txt_app:
        txt_app = txt_app.replace("import centro as C", "import centro as C\n" + importacion)
    
    # Agregar botón en Ajustes
    boton_ajustes = """
 with st.expander('🧠 Centro de Conocimiento (Leer carpetas históricas)', expanded=False):
  st.caption('Coloca tus oficios, PEAs y documentos pasados en la carpeta `datos/documentos_historicos`. Luego presiona el botón para que la IA los lea y los recuerde.')
  if st.button('Escanear Carpeta de Documentos y Aprender', type='primary'):
   try:
    docs, total = IDX.indexar_carpeta(C.DATA / 'documentos_historicos')
    st.success(f'¡Memoria actualizada! Se leyeron {docs} archivos nuevos. Total en memoria: {total} documentos.')
   except Exception as e:
    st.error(f'Error al escanear: {e}')
"""
    txt_app = txt_app.replace(" with st.expander('Instituciones y sedes ACM · Catálogo editable',expanded=False):", boton_ajustes + "\n with st.expander('Instituciones y sedes ACM · Catálogo editable',expanded=False):")
    p_app.write_text(txt_app, encoding="utf-8")
    print("✅ Botón de escaneo agregado en Ajustes.")

print("\n¡TODO LISTO! Reinicia ATRIO.")
