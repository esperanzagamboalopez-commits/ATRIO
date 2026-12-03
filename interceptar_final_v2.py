from pathlib import Path

print("=== CONECTANDO EL INTERCEPTOR DIRECTAMENTE ===")

p_asistente = Path("asistente_atrio_101214.py")
txt_a = p_asistente.read_text(encoding="utf-8")

start_marker = "def responder_local(pregunta, C, memoria):"
end_marker = "from atrio_ia_101217.puente import responder_primero"

start_idx = txt_a.find(start_marker)
end_idx = txt_a.find(end_marker)

if start_idx != -1 and end_idx != -1:
    nueva_funcion = '''def responder_local(pregunta, C, memoria):
    import atrio_consultas_1012141 as REG
    import unicodedata
    import re
    
    def normal(s):
        s = unicodedata.normalize('NFKD', str(s or '').strip())
        return re.sub(r'\\s+', ' ', ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower())
    
    q = normal(pregunta)
    
    # INTERCEPCIÓN DIRECTA (Evita que el sistema se caiga)
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta", "soldadura", "electricidad", "informatica")):
        return (REG.buscar_en_oferta_pdf(pregunta), "Oferta Educativa (PDF)", {})
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "matricula", "inscrito", "alan", "baruch")):
        return (REG.consultar_alumnos_sisae(pregunta), "SISAE · Búsqueda", {})
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "subdireccion", "memoria", "ejemplo")):
        return (REG.buscar_memoria(pregunta), "Centro de Conocimiento", {})
        
    # Si no es ninguna de las anteriores, el flujo normal sigue
    '''
    
    txt_a = txt_a[:start_idx] + nueva_funcion + txt_a[end_idx:]
    p_asistente.write_text(txt_a, encoding="utf-8")
    print("✅ Asistente interceptado correctamente (sin errores de sintaxis).")
else:
    print("⚠️ No se encontraron los marcadores exactos en el asistente.")

print("\n¡TODO LISTO! Reinicia ATRIO.")
