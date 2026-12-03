from pathlib import Path
import re

print("=== ARREGLANDO EL MODELO DEFINITIVO (gemini-3.8-flash) ===")
p = Path("centro.py")
txt = p.read_text(encoding="utf-8")

# 1. Cambiar el modelo a 3.8-flash
txt = txt.replace('modelos = ["gemini-2.5-flash"]', 'modelos = ["gemini-3.8-flash"]')
txt = txt.replace("os.environ['GEMINI_MODELO'] = 'gemini-2.5-flash'", "os.environ['GEMINI_MODELO'] = 'gemini-3.8-flash'")

# 2. Forzar que solo haya 1 intento para que no se quede atorado 10 minutos
if 'GEMINI_MAX_INTENTOS' in txt:
    txt = re.sub(r'os\.environ\[[\'"]GEMINI_MAX_INTENTOS[\'"]\]\s*=\s*[\'"]\d+[\'"]', 'os.environ["GEMINI_MAX_INTENTOS"] = "1"', txt)
else:
    # Si no existe la variable, la inyectamos al principio del else
    txt = txt.replace('if academic is not None:', 'os.environ["GEMINI_MAX_INTENTOS"] = "1"\n  if academic is not None:')

p.write_text(txt, encoding="utf-8")
print("✅ centro.py actualizado. Ahora usa gemini-3.8-flash con 1 solo intento.")
