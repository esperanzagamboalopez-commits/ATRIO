from pathlib import Path
import re

print("=== DEVOLVIENDO LA FUNCIÓN DE BÚSQUEDA A LA MEMORIA ===")

# 1. Agregar la función buscar_en_memoria al indexador
p_idx = Path("indexador_conocimiento.py")
txt_idx = p_idx.read_text(encoding="utf-8")

if "def buscar_en_memoria" not in txt_idx:
    funcion_busqueda = '''
def buscar_en_memoria(pregunta):
    ruta = C.DATA / "memoria_carpetas.json"
    if not ruta.exists(): return None
    try:
        memoria = json.loads(ruta.read_text(encoding="utf-8"))
        stop = ("busca", "oficio", "carpeta", "documento", "pat", "memoria", "ejemplo", "dame", "para", "hacer", "el", "del", "los", "las")
        palabras = [p for p in re.findall(r'[A-Za-z]{3,}', pregunta) if p.lower() not in stop]
        
        if not palabras: return None
        
        mejores = []
        for archivo, texto in memoria.items():
            score = sum(1 for p in palabras if p.lower() in texto.lower())
            if score > 0: mejores.append((score, archivo, texto))
            
        mejores.sort(key=lambda x: x[0], reverse=True)
        if mejores:
            return f"Basado en tu archivo '{mejores[0][1]}':" + chr(10) + chr(10) + mejores[0][2][:2000] + "..."
        return None
    except Exception:
        return None
'''
    txt_idx += "\n" + funcion_busqueda
    p_idx.write_text(txt_idx, encoding="utf-8")
    print("✅ Función 'buscar_en_memoria' devuelta al indexador.")

# 2. Limpiar el Asistente para que no llame directo al indexador y use el nuevo enrutador
p_asistente = Path("asistente_atrio_101214.py")
txt_asistente = p_asistente.read_text(encoding="utf-8")

# Buscar el bloque donde se hacía la llamada al indexador de forma directa y quitarlo
patron_viejo = r'contexto_historico = IDX\.buscar_en_memoria\(pregunta\).*?return \(f"Basado en tus archivos históricos.*?"Centro de Conocimiento Histórico"\)'

if re.search(patron_viejo, txt_asistente, flags=re.DOTALL):
    # Reemplazamos ese bloque roto con nada, porque la lógica ya vive en responder_local / consultas_inteligentes
    txt_asistente = re.sub(patron_viejo, "", txt_asistente, flags=re.DOTALL)
    p_asistente.write_text(txt_asistente, encoding="utf-8")
    print("✅ Llamada directa al indexador eliminada del Asistente (usará el enrutador).")

print("\n¡TODO LISTO! Reinicia ATRIO y haz la prueba final.")
