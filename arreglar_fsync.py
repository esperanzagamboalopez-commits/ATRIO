from pathlib import Path

p = Path("centro.py")
if not p.exists():
    print("ERROR: No se encontró centro.py")
    exit(1)

txt = p.read_text(encoding="utf-8")

old_func = """def _fsync_archivo(path):
    \"\"\"Fuerza a disco el contenido de un archivo ya escrito.\"\"\"
    with open(path,'rb') as stream:
        os.fsync(stream.fileno())"""

new_func = """def _fsync_archivo(path):
    \"\"\"Fuerza a disco el contenido de un archivo ya escrito.\"\"\"
    try:
        # En Windows, fsync requiere permisos de escritura (r+b o wb)
        with open(path, 'r+b') as stream:
            os.fsync(stream.fileno())
    except (OSError, PermissionError):
        # Si el archivo no permite r+b, lo abrimos en solo lectura (fallback)
        with open(path, 'rb') as stream:
            os.fsync(stream.fileno())"""

if old_func in txt:
    txt = txt.replace(old_func, new_func)
    p.write_text(txt, encoding="utf-8")
    print("OK: ¡Parche de Windows aplicado a centro.py! Ya puede guardar en disco.")
else:
    print("Aviso: No se encontró la función exacta. Intentando reemplazo flexible.")
    import re
    txt = re.sub(r'def _fsync_archivo\(path\):.*?os\.fsync\(stream\.fileno\(\)\)', new_func, txt, flags=re.DOTALL)
    p.write_text(txt, encoding="utf-8")
    print("OK: Reemplazo flexible aplicado.")
