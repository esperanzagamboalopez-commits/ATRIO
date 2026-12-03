from pathlib import Path

print("=== ARREGLANDO EL MOTOR DE GENERACIÓN (centro.py) ===")
p = Path("centro.py")
txt = p.read_text(encoding="utf-8")

# Buscar la lista de modelos y reemplazarla por una sola
# En tu código dice algo como: modelos = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"]
patron_viejo = 'modelos = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"]'
patron_nuevo = 'modelos = ["gemini-2.5-flash"]'

if patron_viejo in txt:
    txt = txt.replace(patron_viejo, patron_nuevo)
    print("✅ ¡Lista de modelos limpiada! Ahora solo intentará con gemini-2.5-flash (el más rápido).")
else:
    # Buscar cualquier lista de modelos que empiece con gemini-3.8
    import re
    encontrado = re.search(r'modelos\s*=\s*\[.*?\]', txt)
    if encontrado:
        txt = txt.replace(encontrado.group(0), patron_nuevo)
        print("✅ ¡Lista de modelos limpiada con éxito! (Variante encontrada).")
    else:
        print("⚠️ No se encontró la lista de modelos, pero intentaremos forzar el modelo bueno.")
        # Forzar la variable de entorno por si acaso
        txt = txt.replace('os.environ[\'GEMINI_MODELO\'] = mod', 'os.environ[\'GEMINI_MODELO\'] = "gemini-2.5-flash"')

# Además, limitar los intentos a 2 para que no se tarde
if 'GEMINI_MAX_INTENTOS' not in txt:
    txt = txt.replace('if academic is not None:', 'os.environ["GEMINI_MAX_INTENTOS"] = "2"\n  if academic is not None:')

p.write_text(txt, encoding="utf-8")
print("✅ centro.py actualizado. El motor ya no se colgará.")
