# -*- coding: utf-8 -*-
"""Genera un conjunto de datos FICTICIO de demostración para ATRIO.

No contiene datos personales reales. Sirve para probar todos los módulos
cuando la instalación no incluye la SQLite/SISAE/programación del centro.
Los nombres de alumnos son inventados.
"""
from __future__ import annotations
import json, struct, zipfile, io
from datetime import date, timedelta
from pathlib import Path
from openpyxl import Workbook

import sys, os
ROOT = Path(__file__).resolve().parent.parent
# Paso 0 (seguridad): la demo NUNCA debe escribir en la carpeta de datos
# reales. Antes, si se corría sin --destino, DATA era ROOT/"datos" y el
# script sobrescribía la base real. Ahora el destino por defecto es
# datos_demo/ y escribir en datos/ exige --forzar-datos-reales explícito.
_destino = None
if "--destino" in sys.argv:
    _destino = Path(sys.argv[sys.argv.index("--destino") + 1]).resolve()
elif os.environ.get("ATRIO_DATA_DIR"):
    _destino = Path(os.environ["ATRIO_DATA_DIR"]).resolve()
if _destino is None:
    DATA = ROOT / "datos_demo"
else:
    DATA = _destino
_DATOS_REALES = (ROOT / "datos").resolve()
if DATA.resolve() == _DATOS_REALES and (_DATOS_REALES / "atrio.sqlite3").exists() \
        and "--forzar-datos-reales" not in sys.argv:
    raise SystemExit(
        "SEGURIDAD: el destino es la carpeta de datos reales (datos/) y ya "
        "contiene atrio.sqlite3. La generación de la demo se canceló para no "
        "sobrescribir tus datos. Corre sin --destino (escribe en datos_demo/) "
        "o agrega --forzar-datos-reales solo si sabes lo que haces."
    )
RES = DATA / "recursos"
RES.mkdir(parents=True, exist_ok=True)
(RES / "acm").mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- programación
# (docente, especialidad, [(tipo, curso, poblacion, inicio, fin, horas, horario, aula, obs)])
PROGRAMACION = [
    ("Ana Karen Morales Pérez", "Informática", [
        ("Extensión", "Excel Aplicado a la Administración", 18, date(2026,11,9), date(2026,12,11), 40, "Lunes y Miércoles 09:00 a 11:00", "Taller 3", "Grupo de extensión"),
        ("Regular", "Ofimática Básica", 22, date(2026,11,10), date(2026,12,15), 60, "Martes y Jueves 16:00 a 18:00", "Taller 3", ""),
        ("Repositorio", "Diseño de Bases de Datos", 15, date(2026,11,17), date(2026,12,18), 40, "Viernes 09:00 a 13:00", "Taller 3", "Curso de repositorio"),
    ]),
    ("José Antonio Ramírez Díaz", "Electricidad", [
        ("Extensión", "Instalaciones Eléctricas Residenciales", 16, date(2026,11,9), date(2026,12,11), 40, "Lunes y Miércoles 16:00 a 18:00", "Taller 1", ""),
        ("Regular", "Seguridad en Instalaciones Eléctricas", 20, date(2026,11,12), date(2026,12,17), 30, "Jueves 09:00 a 11:00", "Taller 1", ""),
    ]),
    ("María Elena Cruz Santos", "Cocina", [
        ("Extensión", "Cocina Mexicana Contemporánea", 14, date(2026,11,10), date(2026,12,12), 40, "Martes y Jueves 09:00 a 11:00", "Cocina 2", ""),
        ("Regular", "Higiene y Manipulación de Alimentos", 25, date(2026,11,11), date(2026,12,16), 20, "Miércoles 11:00 a 13:00", "Cocina 2", ""),
    ]),
    ("Lila Inurreta Fernández", "Diseño Gráfico", [
        ("Extensión", "Diseño Digital con Canva", 12, date(2026,11,13), date(2026,12,18), 30, "Viernes 09:00 a 12:00", "Taller 4", ""),
        ("Repositorio", "Identidad Visual para Emprendedores", 10, date(2026,11,16), date(2026,12,18), 30, "Lunes y Miércoles 11:00 a 13:00", "Taller 4", ""),
    ]),
]

def hoja_docente(nombre):
    return nombre[:31]

wb = Workbook(); wb.remove(wb.active)
for docente, esp, cursos in PROGRAMACION:
    ws = wb.create_sheet(hoja_docente(docente))
    ws.cell(1, 1, "25-A-2026A"); ws.cell(1, 2, esp)
    ws.cell(2, 1, "DOCENTE"); ws.cell(2, 2, docente)
    for i, (tipo, curso, pob, ini, fin, hrs, hor, aula, obs) in enumerate(cursos):
        r = 15 + i
        ws.cell(r, 1, tipo); ws.cell(r, 2, curso); ws.cell(r, 4, pob)
        ws.cell(r, 5, ini); ws.cell(r, 6, fin); ws.cell(r, 7, hrs)
        ws.cell(r, 9, hor); ws.cell(r, 10, aula); ws.cell(r, 12, obs)
        for c in (5, 6):
            ws.cell(r, c).number_format = "DD/MM/YYYY"
    ws.column_dimensions["B"].width = 42
wb.save(RES / "PROGRAMACION DE CURSOS.xlsx")

# --------------------------------------------------------------------- padrón
wb = Workbook(); ws = wb.active; ws.title = "DOCENTES"
headers = ["ID DOCENTE", "NOMBRE COMPLETO", "CURP", "CORREO INSTITUCIONAL", "TELÉFONO",
           "TIPO DOCENTE", "RUTA FIRMA (PNG/JPG)", "USO DE FIRMA AUTORIZADO", "OBSERVACIONES", "ESPECIALIDAD DOCENTE"]
ws.append(headers)
for i, (docente, esp, _) in enumerate(PROGRAMACION, 1):
    ws.append([f"DOC{i:03d}", docente, f"XXXX000000XXXXX{i:02d}", f"docente{i}@cecati31.edu.mx",
               f"921000000{i}", "Docente", "", "No", "Registro ficticio de demostración", esp])
wb.save(RES / "Plantilla_Datos_Docentes_PEA_CECATI31.xlsx")

# ----------------------------------------------------------------------- DBF
def dbf_bytes(fields, rows):
    """fields: [(name, length)], rows: list[dict]. Todo tipo C."""
    header_len = 32 + 32 * len(fields) + 1
    record_len = 1 + sum(l for _, l in fields)
    today = date(2026, 11, 9)
    out = io.BytesIO()
    out.write(struct.pack("<BBBB", 0x03, today.year - 1900, today.month, today.day))
    out.write(struct.pack("<I", len(rows)))
    out.write(struct.pack("<HH", header_len, record_len))
    out.write(b"\x00" * 20)
    offset = 1
    for name, length in fields:
        d = bytearray(32)
        nb = name.encode("ascii")[:10]
        d[0:len(nb)] = nb
        d[11] = ord("C")
        d[12:16] = struct.pack("<I", offset)
        d[16] = length
        out.write(bytes(d)); offset += length
    out.write(b"\r")
    for row in rows:
        out.write(b" ")
        for name, length in fields:
            val = str(row.get(name, "") or "")[:length].encode("cp1252", "replace")
            out.write(val.ljust(length, b" "))
    out.write(b"\x1a")
    return out.getvalue()

prog_fields = [("CLAVE_CURS", 12), ("NOM_CURSO", 60), ("DOC_NOM", 45), ("F_INICIO", 8),
               ("F_TERMINO", 8), ("HRS_CURSO", 8), ("PERIODO", 4),
               ("DIA1", 10), ("DIA1A", 10), ("DIA1_DE", 5), ("DIA1_A", 5),
               ("DIA2", 10), ("DIA2A", 10), ("DIA2_DE", 5), ("DIA2_A", 5),
               ("DIA3", 10), ("DIA3A", 10), ("DIA3_DE", 5), ("DIA3_A", 5)]
prog_rows = []
insc_fields = [("ID_ALUMNO", 12), ("NOMBRE", 30), ("A_PATERNO", 25), ("A_MATERNO", 25),
               ("CLV_CURSO", 12), ("PERIODO", 4), ("CURP", 20), ("SEXO", 2)]
insc_rows = []
alumno_id = 1
for docente, esp, cursos in PROGRAMACION:
    for idx, (tipo, curso, pob, ini, fin, hrs, hor, aula, obs) in enumerate(cursos):
        clave = f"C{len(prog_rows)+1:04d}"
        # descomponer horario "Lunes y Miércoles 09:00 a 11:00"
        partes = hor.split()
        dias = []
        h_de = h_a = ""
        try:
            hpos = next(i for i, p in enumerate(partes) if ":" in p)
            dias = [p for p in partes[:hpos] if p.lower() not in ("y", "a", "de")]
            h_de = partes[hpos]; h_a = partes[hpos + 2]
        except Exception:
            pass
        row = {"CLAVE_CURS": clave, "NOM_CURSO": curso, "DOC_NOM": docente,
               "F_INICIO": ini.strftime("%Y%m%d"), "F_TERMINO": fin.strftime("%Y%m%d"),
               "HRS_CURSO": f"{hrs:.1f}", "PERIODO": "2"}
        for d in range(3):
            row[f"DIA{d+1}"] = dias[d] if d < len(dias) else ""
            row[f"DIA{d+1}A"] = ""
            row[f"DIA{d+1}_DE"] = h_de if d < len(dias) else ""
            row[f"DIA{d+1}_A"] = h_a if d < len(dias) else ""
        prog_rows.append(row)
        # alumnos ficticios: 60% de la población prevista, mínimo 3
        n = max(3, int(pob * 0.6))
        nombres = ["Ana", "Luis", "María", "Jorge", "Paola", "Diego", "Sofía", "Raúl", "Elena", "Iván"]
        apellidos = ["Hernández", "García", "Martínez", "López", "Pérez", "Sánchez", "Ramírez", "Torres"]
        for k in range(n):
            insc_rows.append({
                "ID_ALUMNO": f"A{alumno_id:05d}",
                "NOMBRE": nombres[(alumno_id + k) % len(nombres)],
                "A_PATERNO": apellidos[(alumno_id + k) % len(apellidos)],
                "A_MATERNO": apellidos[(alumno_id + k + 3) % len(apellidos)],
                "CLV_CURSO": clave, "PERIODO": "2",
                "CURP": f"XXXX000000HDFXXX{alumno_id:02d}", "SEXO": "H" if k % 2 else "M"})
            alumno_id += 1

esp_fields = [("CLAVE_ESP", 10), ("NOM_ESP", 50)]
esp_rows = [{"CLAVE_ESP": f"E{i:02d}", "NOM_ESP": esp} for i, (_, esp, _) in enumerate(PROGRAMACION, 1)]
lista_fields = [("CLV_CURSO", 12), ("CLAVE_CURS", 12)]
lista_rows = [{"CLV_CURSO": r["CLAVE_CURS"], "CLAVE_CURS": r["CLAVE_CURS"]} for r in prog_rows]

with zipfile.ZipFile(RES / "SISAE.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("PROG_CURSOS1.DBF", dbf_bytes(prog_fields, prog_rows))
    z.writestr("INSCRIPCION.DBF", dbf_bytes(insc_fields, insc_rows))
    z.writestr("ESP.DBF", dbf_bytes(esp_fields, esp_rows))
    z.writestr("LISTAS.DBF", dbf_bytes(lista_fields, lista_rows))

# --------------------------------------------------------------- días inhábiles
dias = ["2026-11-02", "2026-11-16", "2026-12-25", "2027-01-01", "2027-02-02", "2027-03-16"]
(RES / "DIAS_SIN_CLASE.json").write_text(json.dumps(dias, ensure_ascii=False, indent=2), encoding="utf-8")

# Copiar plantillas institucionales NO personales (formato en blanco) si existen,
# para que la demo pueda generar PEA y oficios sin datos de alumnos.
import shutil
_origen_res = ROOT / "datos" / "recursos"
if _origen_res.resolve() != RES.resolve():
    for _nombre in ("PEA_final en blanco.docx",):
        _src = _origen_res / _nombre
        if _src.exists() and not (RES / _nombre).exists():
            shutil.copy2(_src, RES / _nombre)
    _src_acm = _origen_res / "acm"
    if _src_acm.exists():
        (RES / "acm").mkdir(parents=True, exist_ok=True)
        for _f in _src_acm.glob("*.docx"):
            if not (RES / "acm" / _f.name).exists():
                shutil.copy2(_f, RES / "acm" / _f.name)

print("Datos demo generados en", RES)
print("Grupos:", len(prog_rows), "· Inscripciones:", len(insc_rows))
