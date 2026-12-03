import os
import re
import tomllib
from pathlib import Path
from google import genai

print("=== BUSCANDO EL MEJOR MODELO Y GUARDÁNDOLO ===")

# 1. Leer la llave
key = ""
try:
    with open(".streamlit/secrets.toml", "rb") as f:
        key = tomllib.load(f).get("GEMINI_API_KEY", "")
except Exception:
    pass

if not key:
    print("❌ ERROR: No se encontró la llave en secrets.toml")
    exit(1)

# 2. Probar los modelos
modelos = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro", "gemini-3.8-flash"]
mejor_modelo = None

for mod in modelos:
    print(f"Probando `{mod}`... ", end="", flush=True)
    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model=mod,
            contents="Di OK"
        )
        print("✅ ¡FUNCIONA!")
        mejor_modelo = mod
        break
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg:
            print("⚠️ Límite de cuota (429).")
        elif "404" in error_msg:
            print("❌ No existe (404).")
        else:
            print(f"❌ Error: {error_msg[:40]}...")

# 3. Guardarlo en secrets.toml
if mejor_modelo:
    print(f"\nGuardando `{mejor_modelo}` en secrets.toml...")
    ruta = Path(".streamlit/secrets.toml")
    txt = ruta.read_text(encoding="utf-8")
    
    if "GEMINI_MODELO" in txt:
        txt = re.sub(r'GEMINI_MODELO\s*=\s*"[^"]*"', f'GEMINI_MODELO = "{mejor_modelo}"', txt)
    else:
        txt += f'\nGEMINI_MODELO = "{mejor_modelo}"\n'
        
    ruta.write_text(txt, encoding="utf-8")
    print("✅ ¡Archivo actualizado! ATRIO usará este modelo por defecto.")
else:
    print("\n❌ Ningún modelo funcionó. Revisa tu clave o tu conexión a internet.")
