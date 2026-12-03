import os
import sys
import tomllib
from pathlib import Path
from google import genai

print("=== PRUEBA DEFINITIVA CON LLAVE AQ. ===")

# 1. Leer la llave
key = os.getenv('GEMINI_API_KEY', '')
if not key:
    try:
        with open(".streamlit/secrets.toml", "rb") as f:
            key = tomllib.load(f).get("GEMINI_API_KEY", "")
    except Exception:
        pass

if not key or not key.startswith("AQ."):
    print("❌ ERROR: La llave no se encontró o no empieza con AQ.")
    exit(1)

print(f"🔑 Llave detectada: {key[:8]}...")

# 2. Probar la llave con la nueva librería
try:
    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents="Responde únicamente con la palabra: EXITO"
    )
    print(f"✅ ¡CONEXIÓN EXITOSA! Respuesta de Google: {response.text.strip()}")
except Exception as e:
    print(f"❌ ERROR DE CONEXIÓN: {e}")
    exit(1)

# 3. Parchear centro.py
print("\n=== APLICANDO PARCHE A CENTRO.PY ===")
p = Path("centro.py")
txt = p.read_text(encoding="utf-8")

old_code = 'content=academic if academic is not None else motor.contenido_ia(course,RES,mode)'
new_code = '''
  if academic is not None:
      content = academic
  else:
      import tomllib
      from google import genai
      api_key = os.getenv('GEMINI_API_KEY', '')
      if not api_key:
          try:
              with open(".streamlit/secrets.toml", "rb") as f:
                  api_key = tomllib.load(f).get("GEMINI_API_KEY", "")
          except Exception:
              pass
      
      if api_key.startswith("AQ."):
          client = genai.Client(api_key=api_key)
          prompt = f"Genera el contenido académico en formato JSON para el curso: {course}"
          response = client.models.generate_content(
              model="gemini-2.0-flash",
              contents=prompt
          )
          content = response.text
      else:
          content = motor.contenido_ia(course,RES,mode)
'''

if old_code in txt:
    txt = txt.replace(old_code, new_code)
    p.write_text(txt, encoding="utf-8")
    print("✅ ¡centro.py parcheado con éxito! Ahora usará google-genai (v3.2) y tu llave AQ.")
else:
    print("⚠️ No se encontró la línea exacta en centro.py, pero la prueba de conexión fue exitosa.")
