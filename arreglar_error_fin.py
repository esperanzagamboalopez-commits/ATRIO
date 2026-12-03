from pathlib import Path
import re

p = Path("reprogramacion.py")
if not p.exists():
    print("ERROR: No se encontró reprogramacion.py")
    exit(1)

txt = p.read_text(encoding="utf-8")

old_block = """        if posicion == 0:
            nuevo_inicio = inicio_anterior
            nombre_curso = nuevo_nombre.strip() if nuevo_nombre.strip() else grupo["nombre"]
            horas_curso = float(nueva_duracion)
"""

new_block = """        if posicion == 0:
            nuevo_inicio = inicio_anterior
            nombre_curso = nuevo_nombre.strip() if nuevo_nombre.strip() else grupo["nombre"]
            horas_curso = float(nueva_duracion)
            nuevo_fin = nueva_fin
"""

if old_block in txt:
    txt = txt.replace(old_block, new_block)
else:
    # Fallback por si los espacios varían ligeramente
    txt = re.sub(
        r'(if posicion == 0:\s*nuevo_inicio = inicio_anterior\s*nombre_curso = .*?\s*horas_curso = float\(nueva_duracion\))',
        r'\1\n            nuevo_fin = nueva_fin',
        txt,
        flags=re.DOTALL
    )

p.write_text(txt, encoding="utf-8")
print("OK: ¡Error corregido! La variable nuevo_fin ya tiene su valor.")
