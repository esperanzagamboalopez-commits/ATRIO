import re
from pathlib import Path

print("=== CONFIGURANDO EL MODELO DEFINITIVO ===")

# 1. Actualizar secrets.toml
p_secrets = Path(".streamlit/secrets.toml")
txt_secrets = p_secrets.read_text(encoding="utf-8")
if "GEMINI_MODELO" in txt_secrets:
    txt_secrets = re.sub(r'GEMINI_MODELO\s*=\s*"[^"]*"', 'GEMINI_MODELO = "gemini-2.5-flash"', txt_secrets)
else:
    txt_secrets += '\nGEMINI_MODELO = "gemini-2.5-flash"\n'
p_secrets.write_text(txt_secrets, encoding="utf-8")
print("✅ secrets.toml actualizado a gemini-2.5-flash")

# 2. Parchear centro.py para usar este modelo
p_centro = Path("centro.py")
txt_centro = p_centro.read_text(encoding="utf-8")

# Buscamos el parche anterior que intentaba usar el 2.0
old_patch = 'model="gemini-2.0-flash",'
if old_patch in txt_centro:
    txt_centro = txt_centro.replace(old_patch, 'model="gemini-2.5-flash",')
    p_centro.write_text(txt_centro, encoding="utf-8")
    print("✅ centro.py actualizado: ahora usa el modelo gemini-2.5-flash.")
else:
    print("⚠️ No se encontró el parche anterior, pero el secrets.toml ya está listo.")

print("\n¡LISTO! El sistema está configurado con el modelo correcto.")
