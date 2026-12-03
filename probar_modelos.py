import os
import time
from pathlib import Path
import google.genai as genai

# 1. Cargar la clave desde secrets.toml
key = os.getenv('GEMINI_API_KEY', '')
if not key:
    try:
        import tomllib
        with open(".streamlit/secrets.toml", "rb") as f:
            secrets = tomllib.load(f)
            key = secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass

if not key:
    print("❌ ERROR: No se encontró la API KEY en .streamlit/secrets.toml")
    exit(1)

print(f"🔑 Clave detectada: {key[:8]}...{key[-4:]}")
client = genai.Client(api_key=key)

modelos = [
    "gemini-3.8-flash",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-1.5-pro"
]

print("\n=== PROBANDO MODELOS DE GEMINI (Llamada rápida de prueba) ===\n")
for mod in modelos:
    print(f"Probando `{mod}`... ", end="", flush=True)
    inicio = time.time()
    try:
        response = client.models.generate_content(
            model=mod,
            contents="Responde únicamente con la palabra: OK"
        )
        tiempo = time.time() - inicio
        print(f"✅ ¡FUNCIONA! (Tardó {tiempo:.1f} seg) -> Respuesta: {response.text.strip()}")
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg:
            print(f"⚠️ LÍMITE DE CUOTA (429). Espera un minuto.")
        elif "404" in error_msg:
            print(f"❌ MODELO NO ENCONTRADO (404).")
        elif "403" in error_msg:
            print(f"❌ CLAVE INVÁLIDA (403).")
        else:
            print(f"❌ ERROR: {error_msg[:60]}...")

print("\n=== FIN DE LA PRUEBA ===")
