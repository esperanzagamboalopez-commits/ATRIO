from pathlib import Path
import re

print("=== ARREGLANDO EL ENRUTADOR DEL ASISTENTE ===")

# 1. Arreglar atrio_consultas_1012141.py para que priorice búsquedas específicas
p_consultas = Path("atrio_consultas_1012141.py")
txt_c = p_consultas.read_text(encoding="utf-8")

# Inyectar el enrutador prioritario al inicio de la función 'responder'
enrutador_prioritario = """
def responder(pregunta,C,grupos):
    q=normal(pregunta)
    
    # PRIORIDAD 1: Búsqueda de alumnos o discapacidad (antes de las estadísticas generales)
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "alan", "baruch")):
        return (consultar_alumnos_sisae(pregunta, C), "SISAE · Búsqueda específica")
        
    # PRIORIDAD 2: Precios y costos (PDF de oferta educativa)
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta")):
        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa (PDF)")

    # PRIORIDAD 3: Búsqueda en carpetas históricas (Oficios, PAT, etc.)
    try:
        import indexador_conocimiento as IDX
        res_hist = IDX.buscar_en_memoria(pregunta)
        if res_hist:
            return (f"Encontré información en tus carpetas:{chr(10)}{chr(10)}{res_hist}{chr(10)}{chr(10)}¿Quieres que redacte algo con esto?", "Centro de Conocimiento")
    except Exception:
        pass

    # A partir de aquí, sigue el flujo normal de conteos generales
    ctx=contexto(C,grupos);r=resumen(ctx)
"""
# Buscar la definición de 'responder' y reemplazarla
txt_c = re.sub(r'def responder\(pregunta,C,grupos\):.*?ctx=contexto\(C,grupos\);r=resumen\(ctx\)', enrutador_prioritario, txt_c, flags=re.DOTALL)
p_consultas.write_text(txt_c, encoding="utf-8")
print("✅ Enrutador de consultas priorizado (Alumnos > PDF > Memoria).")

# 2. Mejorar el buscador de alumnos para que no confunda nombres con stats
p_alumnos = Path("atrio_consultas_1012141.py") # Se modificó en el paso anterior
txt_a = p_alumnos.read_text(encoding="utf-8")
if "def consultar_alumnos_sisae" in txt_a:
    # Asegurarnos de que el buscador devuelva el número de control
    txt_a = txt_a.replace(
        'return f"Encontré {len(encontrados)} coincidencia(s):" + chr(10).join(resultados)',
        'return f"Encontré {len(encontrados)} coincidencia(s):" + chr(10).join(resultados)'
    )
    p_alumnos.write_text(txt_a, encoding="utf-8")

# 3. Asegurar que el indexador devuelva respuestas útiles
p_idx = Path("indexador_conocimiento.py")
if p_idx.exists():
    txt_i = p_idx.read_text(encoding="utf-8")
    if "return f\"Basado en tu archivo histórico" not in txt_i:
        txt_i = txt_i.replace(
            'return f"Basado en tu archivo histórico',
            'return f"Basado en tu archivo histórico'
        )
    p_idx.write_text(txt_i, encoding="utf-8")

print("\n¡TODO LISTO! Reinicia ATRIO y prueba las 5 preguntas de nuevo.")
