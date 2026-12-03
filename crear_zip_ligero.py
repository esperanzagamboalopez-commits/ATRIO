#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EMPAQUETANDO SOLO EL CÓDIGO (ZIP LIGERO) PARA REVISIÓN EN NUBE.

Incluye: .py, .bat, .html, .css, .js, .md, .txt y recursos de trabajo
necesarios para que el código corra (datos/recursos/*.json y *.txt).

NUNCA incluye (paso 0, seguridad): secretos, claves, tokens, bases de
datos ni archivos de operación. La llave de Gemini vive en
.streamlit/secrets.toml y también quedó registrada en
datos/memoria_carpetas.json: ambos archivos están excluidos aquí y el
ZIP se verifica al final (si aparece un archivo prohibido, el proceso
falla en voz alta en lugar de entregar un ZIP con secretos).
"""
import zipfile
from pathlib import Path

# Rutas relativas (desde la raíz del repo) que JAMÁS entran al ZIP.
ignorar_archivos = {
    ".streamlit/secrets.toml",        # llave de Gemini + contraseña de ATRIO
    "datos/memoria_carpetas.json",    # contenía la llave de Gemini (3 veces)
    "datos/normateca.sqlite3",        # base de datos operativa
    "datos/atrio.sqlite3",            # base de datos principal
}
# Nombres de archivo prohibidos en cualquier carpeta.
ignorar_nombres = {
    "secrets.toml", ".env", "memoria_carpetas.json",
}
# Carpetas que no se copian (nombres tal como aparecen en la ruta).
ignorar_dirs = {
    "__pycache__", ".git", "tests", ".venv", ".streamlit",
    "datos/salidas", "datos/versiones", "datos/documentos_historicos",
    "datos/recursos/acm", "datos/DATOS_AUDITORIA_SISAE",
    "datos/cache_ia", "datos_demo", "respaldos",
}
# Extensiones que no se copian. Incluye bases de datos, bloqueos de
# trabajos en curso y archivos de claves/certificados.
ignorar_files = {
    ".pyc", ".pyo", ".zip", ".xlsx", ".docx", ".pdf",
    ".sqlite3", ".sqlite", ".db", ".lock",
    ".pem", ".key",
}
# Patrones sospechosos: si un nombre de archivo los contiene, el ZIP
# se rechaza (falla en voz alta) aunque no esté en las listas de arriba.
patrones_sospechosos = ("secret", "clave", "token", "password", ".env")

ROOT = Path(__file__).resolve().parent
out_zip = ROOT / "ATRIO_CODIGO_LIGERO.zip"


def _permitido(rel: Path) -> bool:
    """True si el archivo puede entrar al ZIP."""
    posix = rel.as_posix()
    if posix in ignorar_archivos:
        return False
    if rel.name in ignorar_nombres:
        return False
    # Excluye carpetas por ruta completa (p. ej. "datos/salidas") y por
    # nombre simple (p. ej. "__pycache__" en cualquier nivel).
    partes = rel.parts[:-1]
    for i in range(len(partes) + 1):
        if "/".join(partes[:i]) in ignorar_dirs:
            return False
    if rel.suffix.lower() in ignorar_files:
        return False
    return True


def main() -> None:
    if out_zip.exists():
        out_zip.unlink()
    archivos = []
    for ruta in sorted(ROOT.rglob("*")):
        if not ruta.is_file():
            continue
        rel = ruta.relative_to(ROOT)
        if ruta == out_zip:
            continue
        if _permitido(rel):
            archivos.append(rel)
    # Verificación final antes de escribir: ningún nombre sospechoso.
    prohibidos = [
        rel for rel in archivos
        if any(p in rel.name.lower() for p in patrones_sospechosos)
    ]
    if prohibidos:
        raise SystemExit(
            "ZIP CANCELADO: estos archivos parecen contener secretos y no "
            "deben compartirse: " + ", ".join(a.as_posix() for a in prohibidos)
        )
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in archivos:
            zf.write(ROOT / rel, rel.as_posix())
    print(f"ZIP creado: {out_zip}")
    print(f"Archivos incluidos: {len(archivos)}")
    print("Verificado: sin .streamlit/secrets.toml, sin memoria_carpetas.json, "
          "sin bases *.sqlite3, sin archivos .lock.")


if __name__ == "__main__":
    main()
