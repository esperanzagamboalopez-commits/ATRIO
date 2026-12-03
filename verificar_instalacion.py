# -*- coding: utf-8 -*-
"""ATRIO · Verificador de instalación.

Comprueba, sin modificar nada, que el entorno esté listo para operar:
  1. Versión de Python.
  2. Dependencias instaladas.
  3. Módulos del proyecto que importan correctamente.
  4. Carpeta de datos y recursos institucionales presentes.
  5. Integridad de la base SQLite.
  6. Suite de pruebas automatizadas.

Uso:
    python verificar_instalacion.py
    python verificar_instalacion.py --sin-pruebas
"""
from __future__ import annotations
import argparse
import importlib
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OK, FALLA, AVISO = "[OK]  ", "[FALLA]", "[AVISO]"
problemas: list[str] = []
avisos: list[str] = []


def seccion(titulo: str) -> None:
    print("\n" + "=" * 62)
    print(titulo)
    print("=" * 62)


def check_python() -> None:
    seccion("1. Python")
    v = sys.version_info
    print(f"      Versión: {v.major}.{v.minor}.{v.micro}")
    if v < (3, 10):
        print(FALLA, "Se requiere Python 3.10 o superior (recomendado 3.12).")
        problemas.append("Python demasiado antiguo")
    else:
        print(OK, "Versión de Python compatible.")


def check_dependencias() -> None:
    seccion("2. Dependencias")
    requeridas = ["streamlit", "openpyxl", "docx", "fitz", "pandas"]
    for mod in requeridas:
        try:
            importlib.import_module(mod)
            print(OK, mod)
        except Exception as exc:  # noqa: BLE001
            print(FALLA, f"{mod}: {exc}")
            problemas.append(f"Dependencia faltante: {mod}")
    # Opcionales
    for mod, nota in [("pytesseract", "OCR de PDF escaneados"), ("google.genai", "asistente con Gemini")]:
        try:
            importlib.import_module(mod)
            print(OK, f"{mod} (opcional)")
        except Exception:
            print(AVISO, f"{mod} no instalado · {nota} no disponible (opcional).")
            avisos.append(f"Opcional ausente: {mod}")


def check_modulos() -> None:
    seccion("3. Módulos del proyecto")
    modulos = [
        "centro", "interfaz", "tema", "hojas", "orden_menu", "acceso",
        "calendario", "pendientes", "motor_pendientes", "reprogramacion",
        "adaptar_pdf", "asistente_atrio_101214", "asistente_flotante",
        "normateca", "normateca_ui", "pea_biblioteca_109", "pea_wizard_112",
        "pea_historicos_101212", "revisor_pea_112", "acm_oficios", "salida",
        "credenciales", "identidad_programacion", "tablero_inicio",
    ]
    sys.path.insert(0, str(ROOT))
    for m in modulos:
        try:
            importlib.import_module(m)
            print(OK, m)
        except Exception as exc:  # noqa: BLE001
            print(FALLA, f"{m}: {type(exc).__name__}: {exc}")
            problemas.append(f"Módulo no importa: {m}")


def check_datos() -> None:
    seccion("4. Datos y recursos")
    data = Path(os.environ.get("ATRIO_DATA_DIR") or (ROOT / "datos"))
    print(f"      Carpeta de datos: {data}")
    if not data.exists():
        print(AVISO, "La carpeta de datos no existe todavía; se creará al iniciar ATRIO.")
        avisos.append("Carpeta de datos ausente")
        return
    res = data / "recursos"
    requeridos = {
        "PROGRAMACION DE CURSOS.xlsx": "Programación institucional",
        "SISAE.zip": "Corte SISAE (tablas DBF)",
        "Plantilla_Datos_Docentes_PEA_CECATI31.xlsx": "Padrón de docentes",
        "PEA_final en blanco.docx": "Plantilla PEA congelada",
        "DIAS_SIN_CLASE.json": "Días inhábiles",
    }
    for nombre, desc in requeridos.items():
        ruta = res / nombre
        if ruta.exists():
            print(OK, f"{nombre} · {desc}")
        else:
            print(AVISO, f"Falta {nombre} · {desc}")
            avisos.append(f"Recurso faltante: {nombre}")
    acm = res / "acm"
    if acm.exists():
        docs = sorted(p.name for p in acm.glob("*.docx"))
        print(OK, f"Formatos ACM: {', '.join(docs) if docs else 'ninguno'}")
        if not any("Asistencia" in d for d in docs):
            print(AVISO, "No está ACM_Asistencia_Plantilla.xlsx (formato institucional de asistencia).")
            avisos.append("Falta plantilla de asistencia ACM")
    else:
        print(AVISO, "No existe datos/recursos/acm.")
        avisos.append("Carpeta ACM ausente")


def check_sqlite() -> None:
    seccion("5. Base de datos SQLite")
    data = Path(os.environ.get("ATRIO_DATA_DIR") or (ROOT / "datos"))
    db = data / "atrio.sqlite3"
    if not db.exists():
        print(AVISO, "Aún no existe atrio.sqlite3; se creará al primer arranque.")
        avisos.append("SQLite sin crear")
        return
    try:
        con = sqlite3.connect(str(db))
        tablas = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        integridad = con.execute("PRAGMA integrity_check").fetchone()[0]
        grupos = 0
        if "groups" in tablas:
            grupos = con.execute("SELECT COUNT(*) FROM groups").fetchone()[0]
        con.close()
        print(OK, f"Tablas: {', '.join(tablas)}")
        print(OK, f"Integridad: {integridad} · Grupos registrados: {grupos}")
        if integridad.lower() != "ok":
            problemas.append("SQLite con problemas de integridad")
    except Exception as exc:  # noqa: BLE001
        print(FALLA, f"No se pudo leer SQLite: {exc}")
        problemas.append("SQLite ilegible")


def check_pruebas() -> None:
    seccion("6. Pruebas automatizadas")
    try:
        import pytest  # noqa: F401
    except Exception:
        print(AVISO, "pytest no está instalado (pip install -r requirements-dev.txt).")
        avisos.append("pytest ausente")
        return
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q"], cwd=str(ROOT),
                       capture_output=True, text=True)
    salida = (r.stdout or "").strip().splitlines()
    print("\n".join(salida[-6:]) if salida else "(sin salida)")
    if r.returncode != 0:
        problemas.append("Pruebas automatizadas con fallos")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-pruebas", action="store_true", help="Omite la suite de pytest.")
    args = ap.parse_args()

    print("ATRIO · Verificación de instalación")
    print(f"Directorio del proyecto: {ROOT}")
    check_python()
    check_dependencias()
    check_modulos()
    check_datos()
    check_sqlite()
    if not args.sin_pruebas:
        check_pruebas()

    seccion("RESUMEN")
    if problemas:
        print(f"{FALLA} {len(problemas)} problema(s) que impiden operar:")
        for p in problemas:
            print("        ·", p)
    else:
        print(OK, "No hay problemas críticos.")
    if avisos:
        print(f"{AVISO} {len(avisos)} aviso(s):")
        for a in avisos:
            print("        ·", a)
    print()
    if problemas:
        print("Corrige los problemas antes de operar ATRIO.")
        return 1
    print("ATRIO está listo. Inicia con INICIAR_ATRIO.bat (Windows) o")
    print("  python -m streamlit run app.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
