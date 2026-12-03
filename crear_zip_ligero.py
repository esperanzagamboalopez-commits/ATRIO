import zipfile
import os
from pathlib import Path

print("=== EMPAQUETANDO SOLO EL CÓDIGO (ZIP LIGERO) ===")

root = Path(".").resolve()
out_zip = root / "ATRIO_CODIGO_LIGERO.zip"

# Carpetas y archivos que NO vamos a incluir (Datos pesados o basura)
ignorar_dirs = {
    "__pycache__", ".git", "tests", ".venv",
    "datos/salidas",        # Aquí están todos los PEAs generados (Pesado)
    "datos/versiones",      # Respaldos automáticos del Excel (Pesado)
    "datos/documentos_historicos", # Tus carpetas de oficios (Pesado)
    "datos/recursos/acm"    # Los formatos Word de ACM
}
ignorar_files = {".pyc", ".pyo", ".zip", ".xlsx", ".docx", ".pdf"}

with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
    for file in root.rglob("*"):
        if not file.is_file():
            continue
            
        rel_path = file.relative_to(root)
        rel_str = str(rel_path).replace("\\", "/")
        
        # Ignorar archivos pesados o de sistema
        if any(rel_str.startswith(d) for d in ignorar_dirs):
            continue
        if file.suffix.lower() in ignorar_files:
            continue
        if file.name == out_zip.name or file.name == "atrio.sqlite3":
            continue

        # Copiar solo código y configuraciones
        z.write(file, rel_path)

tam_mb = out_zip.stat().st_size / (1024 * 1024)
print(f"✅ ¡Éxito! Archivo creado: ATRIO_CODIGO_LIGERO.zip")
print(f"Peso del archivo: {tam_mb:.2f} MB")
