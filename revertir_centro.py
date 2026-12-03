from pathlib import Path
import re

p = Path("centro.py")
txt = p.read_text(encoding="utf-8")

# El bloque que inyectamos antes (con la lógica AQ.)
patron_bloque = r"  if academic is not None:.*?content = motor\.contenido_ia\(course,RES,mode\)"
# La línea original de ATRIO
linea_original = "  content=academic if academic is not None else motor.contenido_ia(course,RES,mode)"

if "api_key.startswith(\"AQ.\")" in txt:
    txt = re.sub(patron_bloque, linea_original, txt, flags=re.DOTALL)
    p.write_text(txt, encoding="utf-8")
    print("OK: ¡centro.py revertido a su estado original! (El motor de ATRIO vuelve a tener el control).")
else:
    print("OK: El archivo centro.py ya está en su estado original, no se requieren cambios.")
