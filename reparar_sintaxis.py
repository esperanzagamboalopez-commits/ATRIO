from pathlib import Path
import re

print("=== REPARANDO SINTAXIS EN LOS ARCHIVOS DEL ASISTENTE ===")

# 1. Reparar atrio_consultas_1012141.py
p_consultas = Path("atrio_consultas_1012141.py")
if p_consultas.exists():
    lines = p_consultas.read_text(encoding="utf-8").splitlines()
    new_lines = []
    skip_next = False
    for line in lines:
        if skip_next:
            skip_next = False
            continue
        if "lineas = texto.split('" in line and ")" not in line:
            new_lines.append("                lineas = texto.split(chr(10))")
            skip_next = True
        elif "lineas = texto.split('" in line and ")" in line:
            new_lines.append("                lineas = texto.split(chr(10))")
        else:
            new_lines.append(line)
    
    p_consultas.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print("✅ atrio_consultas_1012141.py reparado (búsqueda de precios en PDF).")

# 2. Reparar indexador_conocimiento.py (por si acaso)
p_indexador = Path("indexador_conocimiento.py")
if p_indexador.exists():
    txt = p_indexador.read_text(encoding="utf-8")
    # Reemplazar cualquier \n roto por chr(10) para evitar problemas
    txt = re.sub(r'texto\.split\(\'\n\'\)', 'texto.split(chr(10))', txt)
    txt = re.sub(r'"\\n"\.join\(', '"\\n".join(', txt)
    p_indexador.write_text(txt, encoding="utf-8")
    print("✅ indexador_conocimiento.py verificado.")

print("\n¡TODO LISTO! Reinicia ATRIO y prueba de nuevo.")
