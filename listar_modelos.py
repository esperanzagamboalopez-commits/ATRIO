import os
import tomllib
import requests

print("=== LISTA OFICIAL DE MODELOS PARA TU CLAVE AQ. ===\n")

# 1. Leer la llave
key = ""
try:
    with open(".streamlit/secrets.toml", "rb") as f:
        key = tomllib.load(f).get("GEMINI_API_KEY", "")
except Exception:
    pass

if not key:
    print("❌ No se encontró la llave en secrets.toml")
    exit(1)

# 2. Hacer la consulta directa a la API de Google (Súper rápido)
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
try:
    response = requests.get(url, timeout=10)
    response.raise_for_status() # Si hay error 401 o 404, lo atrapa aquí
    
    data = response.json()
    print("✅ ¡Conexión exitosa con Google! Estos son los modelos disponibles:\n")
    
    for model in data.get("models", []):
        # Solo mostrar los que sirven para generar texto (no los de visión o embedding)
        if "generateContent" in model.get("supportedGenerationMethods", []):
            print(f"👉 {model['name']}")
            
except Exception as e:
    print(f"❌ Error al conectar: {e}")
