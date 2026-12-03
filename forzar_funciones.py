from pathlib import Path
import re

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

# 1. Eliminar cualquier rastro de las funciones viejas para evitar conflictos
txt = re.sub(r'def _crear_reporte_excel.*?(?=def |\Z)', '', txt, flags=re.DOTALL)
txt = re.sub(r'def _guardar_borrador.*?(?=def |\Z)', '', txt, flags=re.DOTALL)
txt = re.sub(r'def _obtener_borradores.*?(?=def |\Z)', '', txt, flags=re.DOTALL)
txt = re.sub(r'def _eliminar_borrador.*?(?=def |\Z)', '', txt, flags=re.DOTALL)

# 2. Definir las funciones limpias
funciones_extra = """
def _crear_reporte_excel(cambios, docente):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from io import BytesIO
    from datetime import datetime

    wb = Workbook()
    ws = wb.active
    ws.title = "Reprogramacion"

    ws.merge_cells("A1:G1")
    ws["A1"] = "CECATI N.º 31 · JEFATURA DE CAPACITACIÓN"
    ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="603048")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.merge_cells("A2:G2")
    ws["A2"] = "REPORTE DE SIMULACIÓN DE REPROGRAMACIÓN"
    ws["A2"].font = Font(bold=True, size=12, color="603048")
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 25

    ws["A4"] = "Docente:"
    ws["B4"] = docente
    ws["A5"] = "Fecha de emisión:"
    ws["B5"] = datetime.now().strftime("%d/%m/%Y")
    ws["A6"] = "Estatus:"
    ws["B6"] = "BORRADOR PENDIENTE DE AUTORIZACIÓN"
    ws["B6"].font = Font(bold=True, color="B91C1C")

    headers = ["Curso", "Horas", "Inicio Anterior", "Nuevo Inicio", "Término Anterior", "Nuevo Término", "PEA Nuevo"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(8, i, h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="FF1493")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[8].height = 30

    def fmt(d):
        if not d: return ""
        y, m, day = d.split("-")
        return f"{day}/{m}/{y}"

    for i, c in enumerate(cambios, 9):
        ws.cell(i, 1, c["nombre_nuevo"])
        ws.cell(i, 2, float(c["horas_nuevas"]))
        ws.cell(i, 3, fmt(c["inicio_anterior"]))
        ws.cell(i, 4, fmt(c["inicio_nuevo"]))
        ws.cell(i, 5, fmt(c["fin_anterior"]))
        ws.cell(i, 6, fmt(c["fin_nuevo"]))
        ws.cell(i, 7, "SÍ" if c.get("requiere_pea") else "No")
        for col in range(1, 8):
            ws.cell(i, col).border = Border(bottom=Side(style="thin", color="DDDDDD"))

    ws.column_dimensions['A'].width = 35
    ws.column_dimensions['B'].width = 8
    for col in ['C','D','E','F']: ws.column_dimensions[col].width = 15
    ws.column_dimensions['G'].width = 10

    out = BytesIO()
    wb.save(out)
    return out.getvalue()

def _guardar_borrador(cambios, docente):
    import json, uuid
    from datetime import datetime
    ruta = C.DATA / "borradores_reprogramacion.json"
    datos = []
    if ruta.exists():
        try: datos = json.loads(ruta.read_text(encoding="utf-8"))
        except Exception: pass
    nuevo_id = str(uuid.uuid4())[:8]
    datos.append({
        "id": nuevo_id,
        "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "docente": docente,
        "cambios": cambios
    })
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return nuevo_id

def _obtener_borradores():
    import json
    ruta = C.DATA / "borradores_reprogramacion.json"
    if ruta.exists():
        try: return json.loads(ruta.read_text(encoding="utf-8"))
        except Exception: return []
    return []

def _eliminar_borrador(borrador_id):
    import json
    ruta = C.DATA / "borradores_reprogramacion.json"
    if ruta.exists():
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        datos = [d for d in datos if d["id"] != borrador_id]
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")

"""

# 3. Insertar justo después de importar centro as C
if "import centro as C" in txt:
    txt = txt.replace("import centro as C", "import centro as C\n" + funciones_extra)
else:
    # Si no encuentra el import, lo pone al principio de todo
    txt = funciones_extra + txt

p.write_text(txt, encoding="utf-8")
print("OK: ¡Limpieza profunda realizada y funciones inyectadas!")
