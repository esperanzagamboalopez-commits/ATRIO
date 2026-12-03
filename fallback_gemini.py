from pathlib import Path
import re

p = Path("centro.py")
txt = p.read_text(encoding="utf-8")

# Buscamos la línea exacta donde el sistema llama a la IA
old_code = """  content=academic if academic is not None else motor.contenido_ia(course,RES,mode)"""
new_code = """  if academic is not None:
      content = academic
  else:
      modelos = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"]
      content = None
      ultimo_error = None
      for mod in modelos:
          os.environ['GEMINI_MODELO'] = mod
          try:
              if progress: progress.stage(f'Intentando generar con el modelo {mod}...')
              content = motor.contenido_ia(course, RES, mode)
              if content: break
          except Exception as e:
              ultimo_error = e
              if progress: progress.stage(f'El modelo {mod} falló. Probando el siguiente...')
              continue
      if not content:
          raise ValueError(f"Se intentó con varios modelos de Gemini, pero todos fallaron. Último error: {ultimo_error}")"""

if old_code in txt:
    txt = txt.replace(old_code, new_code)
    p.write_text(txt, encoding="utf-8")
    print("OK: ¡Sistema de respaldo (Fallback) inyectado en centro.py! Ahora probará 4 modelos seguidos.")
else:
    print("AVISO: No se encontró la línea exacta. Buscando variante...")
    # Buscador flexible por si los espacios cambian
    match = re.search(r'(\s+)content=academic if academic is not None else motor\.contenido_ia\(course,RES,mode\)', txt)
    if match:
        indent = match.group(1)
        new_code_flex = new_code.replace("  ", indent)
        txt = txt.replace(match.group(0), new_code_flex)
        p.write_text(txt, encoding="utf-8")
        print("OK: ¡Sistema de respaldo inyectado con indentación flexible!")
    else:
        print("ERROR: No se pudo encontrar la línea de generación de IA en centro.py")
