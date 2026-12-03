# -*- coding: utf-8 -*-
"""ATRIO · Preparar una instalación operativa limpia (datos reales).

Crea la estructura de carpetas de operación y verifica qué archivos
institucionales ya están presentes y cuáles debes proporcionar.

NUNCA sobrescribe bases de datos ni recursos existentes: si encuentra algo,
lo respeta y lo informa. No inventa datos.

Uso:
    python preparar_operacion_real.py
    python preparar_operacion_real.py --carpeta D:\\ATRIO_DATOS
"""
from __future__ import annotations
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent

REQUERIDOS = [
    ("PROGRAMACION DE CURSOS.xlsx", "Programación institucional (Excel por especialidad)",
     "Colócalo en datos/recursos/. Debe conservar hojas, encabezados y filas originales."),
    ("SISAE.zip", "Corte SISAE con PROG_CURSOS1.DBF, INSCRIPCION.DBF, ESP.DBF, LISTAS.DBF",
     "Colócalo en datos/recursos/. Es el ZIP que exporta SISAE."),
    ("Plantilla_Datos_Docentes_PEA_CECATI31.xlsx", "Padrón de docentes (hoja DOCENTES)",
     "Colócalo en datos/recursos/."),
    ("PEA_final en blanco.docx", "Plantilla PEA institucional CONGELADA",
     "Colócalo en datos/recursos/. No se modifica su estructura."),
    ("DIAS_SIN_CLASE.json", "Días inhábiles del ciclo (lista de fechas ISO)",
     "Colócalo en datos/recursos/ o en la raíz del proyecto."),
]
OPCIONALES = [
    ("acm/ACM_Asistencia_Plantilla.xlsx", "Plantilla institucional de listas de asistencia ACM",
     "Colócala en datos/recursos/acm/. Sin ella no se generan listas con formato institucional."),
    ("acm/Formato_Asignacion.docx", "Formato ACM · Asignación", "datos/recursos/acm/"),
    ("acm/Formato_Presentacion.docx", "Formato ACM · Presentación", "datos/recursos/acm/"),
    ("acm/Formato_Vinculacion.docx", "Formato ACM · Vinculación", "datos/recursos/acm/"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default=None,
                    help="Carpeta de datos a usar (por defecto datos/). Se exporta como ATRIO_DATA_DIR.")
    args = ap.parse_args()

    data = Path(args.carpeta).resolve() if args.carpeta else (ROOT / "datos")
    res = data / "recursos"
    for d in (data, res, res / "acm", data / "salidas", data / "versiones"):
        d.mkdir(parents=True, exist_ok=True)

    print("ATRIO · Preparación de operación real")
    print("=" * 62)
    print(f"Carpeta de datos: {data}")
    print()
    print("Estructura creada (sin borrar nada existente):")
    for d in (data, res, res / "acm", data / "salidas", data / "versiones"):
        print("  ·", d.relative_to(ROOT) if str(d).startswith(str(ROOT)) else d)

    db = data / "atrio.sqlite3"
    print()
    if db.exists():
        print(f"[OK]    Ya existe una base de datos: {db}")
        print("        NO se sobrescribe. Si quieres empezar de cero, renómbrala antes.")
    else:
        print("[AVISO] Aún no existe atrio.sqlite3; se creará vacía al primer arranque.")

    print()
    print("Recursos OBLIGATORIOS:")
    faltan = []
    for nombre, desc, donde in REQUERIDOS:
        ruta = res / nombre
        if ruta.exists():
            print(f"  [OK]    {nombre}")
        else:
            print(f"  [FALTA] {nombre}")
            print(f"          {desc}")
            print(f"          → {donde}")
            faltan.append(nombre)

    print()
    print("Recursos OPCIONALES:")
    for nombre, desc, donde in OPCIONALES:
        ruta = res / nombre
        if ruta.exists():
            print(f"  [OK]    {nombre}")
        else:
            print(f"  [FALTA] {nombre} · {desc} → {donde}")

    print()
    print("=" * 62)
    if faltan:
        print(f"Faltan {len(faltan)} recurso(s) obligatorio(s). Colócalos y vuelve a ejecutar.")
        print("ATRIO no inventará ni sustituirá información institucional.")
        return 1
    print("Todos los recursos obligatorios están presentes.")
    print()
    if args.carpeta:
        print("Para operar con esta carpeta, define la variable de entorno antes de iniciar:")
        print(f'  set ATRIO_DATA_DIR={data}')
    print("Inicia ATRIO con: INICIAR_ATRIO.bat  (o  python -m streamlit run app.py)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
