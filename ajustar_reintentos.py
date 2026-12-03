from pathlib import Path
import re

print("=== AJUSTANDO REINTENTOS A 3 ===")
p = Path("centro.py")
txt = p.read_text(encoding="utf-8")

# Cambiar de 1 intento a 3 intentos
if 'GEMINI_MAX_INTENTOS' in txt:
    txt = re.sub(r'os\.environ\[[\'"]GEMINI_MAX_INTENTOS[\'"]\]\s*=\s*[\'"]\d+[\'"]', 'os.environ["GEMINI_MAX_INTENTOS"] = "3"', txt)
    print("✅ Variable GEMINI_MAX_INTENTOS ajustada a 3.")
else:
    txt = txt.replace('if academic is not None:', 'os.environ["GEMINI_MAX_INTENTOS"] = "3"\n  if academic is not None:')
    print("✅ Variable GEMINI_MAX_INTENTOS inyectada en 3.")

p.write_text(txt, encoding="utf-8")
