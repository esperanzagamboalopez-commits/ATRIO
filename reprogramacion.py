# -*- coding: utf-8 -*-
"""Reprogramación operativa: simulación, respaldo y aplicación coordinada Excel/SQLite."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
import json
import os
import re
import shutil
import tempfile
import uuid

import streamlit as st
from openpyxl import load_workbook
import centro as C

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



DIAS_MAP = {
    "LUNES": 0, "MARTES": 1, "MIERCOLES": 2, "MIÉRCOLES": 2,
    "JUEVES": 3, "VIERNES": 4, "SABADO": 5, "SÁBADO": 5, "DOMINGO": 6,
}
FESTIVOS_DEFAULT = [date(2026, 11, 2), date(2026, 11, 16), date(2026, 12, 25), date(2027, 1, 1)]
CIERRE_CICLO = date(2027, 6, 30)


def _a_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value:
        raw = str(value).strip()[:10]
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(raw, fmt).date()
            except ValueError:
                pass
    raise ValueError(f"Fecha no válida: {value!r}")


def _fmt_fecha(value):
    try:
        return _a_date(value).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return "" if value is None else str(value)


def _nombre_dias(dias):
    nombres = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    return ", ".join(nombres[d] for d in sorted(set(dias)))


def _obtener_festivos():
    ruta = C.ruta_dias_sin_clase()
    if ruta is None:
        st.warning(
            "No se encontró DIAS_SIN_CLASE.json. Se usa la lista de respaldo; "
            "revisa los días inhábiles antes de aplicar."
        )
        return FESTIVOS_DEFAULT
    try:
        valores = json.loads(ruta.read_text(encoding="utf-8-sig"))
        return [_a_date(x) for x in valores]
    except Exception as exc:
        st.error(f"No se pudo leer DIAS_SIN_CLASE.json: {exc}")
        return FESTIVOS_DEFAULT


def _parsear_dias(texto):
    if not isinstance(texto, str):
        return []
    texto = texto.upper().replace("MIÉRCOLES", "MIERCOLES").replace("SÁBADO", "SABADO")
    texto = re.sub(r"\s+", " ", texto)
    hallados = [num for dia, num in DIAS_MAP.items() if re.search(r"\b" + re.escape(dia) + r"\b", texto)]
    if len(hallados) >= 2:
        # "lunes a viernes" representa el rango completo; "lunes y miércoles", solo esos días.
        m = re.search(r"\b(LUNES|MARTES|MIERCOLES|JUEVES|VIERNES|SABADO|DOMINGO)\s+A\s+(LUNES|MARTES|MIERCOLES|JUEVES|VIERNES|SABADO|DOMINGO)\b", texto)
        if m:
            a, b = DIAS_MAP[m.group(1)], DIAS_MAP[m.group(2)]
            return list(range(a, b + 1)) if a <= b else list(range(a, 7)) + list(range(0, b + 1))
        return sorted(set(hallados))
    return sorted(set(hallados))


def _extraer_horario(horario_str):
    if not isinstance(horario_str, str):
        return []
    texto = horario_str.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    bloques = []
    for linea in texto.splitlines() or [texto]:
        linea = linea.strip()
        if not linea:
            continue
        matches = list(re.finditer(r"(\d{1,2}):(\d{2})\s*(?:A|[-–])\s*(\d{1,2}):(\d{2})", linea, re.I))
        for i, match in enumerate(matches):
            inicio = int(match.group(1)) * 60 + int(match.group(2))
            fin = int(match.group(3)) * 60 + int(match.group(4))
            dias = _parsear_dias(linea[:match.start()])
            if not dias and i:
                dias = _parsear_dias(linea[matches[i - 1].end():match.start()])
            if dias and fin > inicio:
                bloques.append({"dias": dias, "duracion": (fin - inicio) / 60, "hora_ini_min": inicio})
    return bloques


def _clave_carril(horario_str):
    bloques = _extraer_horario(horario_str)
    if not bloques:
        return None
    return tuple(sorted((tuple(sorted(b["dias"])), round(b["duracion"], 2), b["hora_ini_min"]) for b in bloques))


def _siguiente_dia_habil(desde, dias, festivos):
    actual = desde
    for _ in range(370):
        if actual.weekday() in dias and actual not in festivos:
            return actual
        actual += timedelta(days=1)
    return None


def _calcular_fecha_fin(inicio, horas_req, bloques, festivos):
    if inicio is None:
        return None, 0
    actual, acumuladas = inicio, 0.0
    limite = CIERRE_CICLO + timedelta(days=365)
    while actual <= limite:
        if actual not in festivos:
            acumuladas += sum(b["duracion"] for b in bloques if actual.weekday() in b["dias"])
            if acumuladas + 1e-9 >= float(horas_req):
                return actual, acumuladas
        actual += timedelta(days=1)
    return None, acumuladas


def _dif_habiles(inicio, fin, dias, festivos):
    actual, total = inicio, 0
    while actual <= fin:
        if actual.weekday() in dias and actual not in festivos:
            total += 1
        actual += timedelta(days=1)
    return total


def _grupo_incluido(g):
    """Usa la misma regla central para todas las operaciones sobre grupos."""
    return C.grupo_incluido_en_actualizacion(g)


def _planificar_cascada(data, curso_id, nueva_fin, subsecuentes_mods, festivos):
    operativos = [g for g in data if _grupo_incluido(g)]
    seleccionado = next((g for g in operativos if g.get("id") == curso_id), None)
    if seleccionado is None:
        raise ValueError("El curso seleccionado no participa en la actualización actual.")
    clave = _clave_carril(seleccionado.get("horario", ""))
    if not clave:
        raise ValueError("El horario no permite identificar con seguridad el carril de reprogramación.")
    carril = [g for g in operativos if g.get("hoja") == seleccionado.get("hoja") and _clave_carril(g.get("horario", "")) == clave]
    carril.sort(key=lambda g: (_a_date(g["inicio"]), int(g.get("fila") or 0)))
    indice = next(i for i, g in enumerate(carril) if g["id"] == curso_id)
    afectados = carril[indice:]
    cambios, cursor_fin = [], nueva_fin

    for posicion, grupo in enumerate(afectados):
        bloques = _extraer_horario(grupo.get("horario", ""))
        if not bloques:
            raise ValueError(f"No se pudo interpretar el horario de {grupo.get('nombre', 'un curso')}.")
        inicio_anterior, fin_anterior = _a_date(grupo["inicio"]), _a_date(grupo["fin"])
        
        if posicion == 0:
            nuevo_inicio = inicio_anterior
            nuevo_fin = nueva_fin
            nombre_curso = grupo["nombre"]
            horas_curso = float(grupo["duracion"])
        else:
            mods = subsecuentes_mods.get(grupo["id"], {})
            nombre_curso = str(mods.get("nombre", grupo["nombre"])).strip() or grupo["nombre"]
            horas_curso = float(mods.get("duracion", grupo["duracion"]))
            
            dias = sorted({d for b in bloques for d in b["dias"]})
            nuevo_inicio = _siguiente_dia_habil(cursor_fin + timedelta(days=1), dias, festivos)
            nuevo_fin, _ = _calcular_fecha_fin(nuevo_inicio, horas_curso, bloques, festivos)
            if nuevo_fin is None:
                raise ValueError(f"No fue posible calcular el término de {nombre_curso}.")

        cambios.append({
            "id": grupo["id"], "fingerprint": grupo.get("fingerprint"),
            "hoja": grupo["hoja"], "fila": int(grupo["fila"]),
            "curso": grupo["nombre"], "horas": float(grupo["duracion"]),
            "nombre_nuevo": nombre_curso, "horas_nuevas": horas_curso,
            "inicio_anterior": inicio_anterior.isoformat(), "fin_anterior": fin_anterior.isoformat(),
            "inicio_nuevo": nuevo_inicio.isoformat(), "fin_nuevo": nuevo_fin.isoformat(),
            "horario": grupo.get("horario", ""),
            "requiere_pea": nombre_curso != grupo["nombre"]
        })
        cursor_fin = nuevo_fin
    return cambios

def _actualizar_excel_y_db_impl(cambios, excel_path=None):
    import tempfile
    import shutil
    import os
    
    excel = C.RES / "PROGRAMACION DE CURSOS.xlsx"
    if not excel.is_file():
        raise FileNotFoundError(f"No se encontró la programación: {excel}")

    wb = load_workbook(excel)
    try:
        for cambio in cambios:
            hoja, fila = cambio["hoja"], int(cambio["fila"])
            if hoja not in wb.sheetnames or fila < 1 or fila > wb[hoja].max_row:
                raise ValueError(f"No se encontró la fila original del curso {cambio['curso']}.")
            ws = wb[hoja]

            ws.cell(fila, 2).value = cambio.get("nombre_nuevo", cambio["curso"])
            y, m, d = cambio["inicio_nuevo"].split("-")
            ws.cell(fila, 5).value = datetime(int(y), int(m), int(d))
            y, m, d = cambio["fin_nuevo"].split("-")
            ws.cell(fila, 6).value = datetime(int(y), int(m), int(d))
            ws.cell(fila, 7).value = float(cambio.get("horas_nuevas", cambio["horas"]))

        marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = C.ARCH / f"PROGRAMACION_BACKUP_{marca}.xlsx"
        shutil.copy2(excel, backup)

        # Guardar en un temporal y forzar copia sobre el original
        fd, temp_path = tempfile.mkstemp(suffix=".xlsx", dir=str(excel.parent))
        os.close(fd)
        wb.save(temp_path)
        
        # Cerrar el workbook antes de copiar
        wb.close()
        
        # Forzar la copia del temporal sobre el archivo real
        shutil.copyfile(temp_path, excel)
        os.unlink(temp_path)

        # Actualizar SQLite
        operation_id = str(uuid.uuid4())
        with C.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            for cambio in cambios:
                row = conn.execute("SELECT payload FROM groups WHERE id=?", (cambio["id"],)).fetchone()
                if row:
                    payload = json.loads(row["payload"])
                    payload["nombre"] = cambio.get("nombre_nuevo", cambio["curso"])
                    payload["duracion"] = cambio.get("horas_nuevas", cambio["horas"])
                    payload["inicio"] = cambio["inicio_nuevo"]
                    payload["fin"] = cambio["fin_nuevo"]
                    nueva_huella = C.fingerprint(payload)
                    conn.execute("UPDATE groups SET fingerprint=?, payload=? WHERE id=?", 
                                 (nueva_huella, json.dumps(payload, ensure_ascii=False, default=str), cambio["id"]))

            conn.execute("INSERT INTO events(at,group_id,action,payload) VALUES(?,?,?,?)",
                (C.now(), None, "Reprogramación aplicada", json.dumps({
                    "grupos_actualizados": len(cambios), "respaldo": str(backup),
                    "archivo": str(excel), "operation_id": operation_id,
                }, ensure_ascii=False)))

        C.set_setting('programacion_sha256', C.sha(excel.read_bytes()))

        # Verificar que el archivo no se haya corrompido
        with open(excel, 'rb') as f:
            datos_frescos = f.read()
        if not datos_frescos.startswith(b'PK'):
            raise ValueError("El archivo Excel se corrompió al guardar.")

        return backup, excel
        
    except Exception as e:
        try:
            wb.close()
        except Exception:
            pass
        raise e

def _actualizar_excel_y_db(cambios, excel_path=None):
    """Serializa operaciones y recupera cualquier journal pendiente antes de aplicar."""
    with C.programacion_lock():
        C.recuperar_programacion()
        return _actualizar_excel_y_db_impl(cambios, excel_path)


def _crear_reporte_word(cambios, docente):
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from io import BytesIO
    from datetime import datetime
    
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2)
    sec.bottom_margin = Cm(2)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)
    
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(10)
    
    # Encabezado
    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run('CENTRO DE CAPACITACIÓN PARA EL TRABAJO INDUSTRIAL N.º 31\nJEFATURA DE CAPACITACIÓN')
    r.bold = True
    r.font.size = Pt(12)
    
    # Título
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run('\nREPORTE DE SIMULACIÓN DE REPROGRAMACIÓN\n')
    r.bold = True
    r.font.size = Pt(14)
    
    doc.add_paragraph(f'Docente: {docente}')
    doc.add_paragraph(f'Fecha de emisión: {datetime.now().strftime("%d/%m/%Y")}')
    doc.add_paragraph('A continuación, se presentan los ajustes de fechas y horas propuestos para su revisión. Estos cambios NO se han aplicado al sistema oficial todavía.\n')
    
    # Tabla
    table = doc.add_table(rows=1, cols=6)
    table.style = 'Table Grid'
    table.alignment = 1 # Center
    
    hdr_cells = table.rows[0].cells
    headers = ['Curso', 'Horas', 'Inicio Anterior', 'Nuevo Inicio', 'Término Anterior', 'Nuevo Término']
    for i, htext in enumerate(headers):
        hdr_cells[i].text = htext
        hdr_cells[i].paragraphs[0].runs[0].bold = True
        
    for c in cambios:
        row_cells = table.add_row().cells
        row_cells[0].text = c["nombre_nuevo"]
        row_cells[1].text = f"{c['horas_nuevas']:g}"
        
        # Formatear fechas (cambiando YYYY-MM-DD a DD/MM/YYYY)
        def fmt(d):
            if not d: return ""
            y, m, day = d.split("-")
            return f"{day}/{m}/{y}"
            
        row_cells[2].text = fmt(c["inicio_anterior"])
        row_cells[3].text = fmt(c["inicio_nuevo"])
        row_cells[4].text = fmt(c["fin_anterior"])
        row_cells[5].text = fmt(c["fin_nuevo"])
        
        if c.get("requiere_pea"):
            row_cells[0].text += " (*)"
            
    if any(c.get("requiere_pea") for c in cambios):
        doc.add_paragraph('\n(*) El cambio de nombre requiere la elaboración de un nuevo PEA.')
        
    doc.add_paragraph('\n\n')
    
    # Firmas
    f1 = doc.add_paragraph()
    f1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    f1.add_run('________________________________________\nFirma de conformidad del Docente')
    
    doc.add_paragraph('\n\n')
    
    f2 = doc.add_paragraph()
    f2.alignment = WD_ALIGN_PARAGRAPH.LEFT
    f2.add_run('________________________________________\nJefatura de Capacitación')
    
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()

def render_reprogramacion(data, today):
    st.markdown("""
    <style>
    .reprog-hero { background: var(--atrio-hero-gradient); border: 1px solid var(--atrio-borde); border-left: 6px solid var(--atrio-neon); border-radius: 15px; padding: 22px 26px; margin-bottom: 20px; box-shadow: var(--atrio-sombra); }
    .reprog-hero h1 { margin: 0; font-family: Georgia, serif; font-size: 32px; color: var(--atrio-titulo); }
    .reprog-hero p { margin: 5px 0 0; font-family: Georgia, serif; color: var(--atrio-tinta); font-size: 14px; }
    .reprog-eyebrow { font-size: 10px; font-weight: 800; letter-spacing: 1.5px; color: var(--atrio-oro); margin-bottom: 8px; }
    </style>
    <div class="reprog-hero">
        <div class="reprog-eyebrow">JEFATURA DE CAPACITACIÓN</div>
        <h1>Reprogramación en cascada</h1>
        <p>Simula, guarda borradores y exporta reportes para autorización.</p>
    </div>
    """, unsafe_allow_html=True)

    # --- SECCIÓN DE BORRADORES GUARDADOS ---
    borradores = _obtener_borradores()
    if borradores:
        with st.expander(f"📁 Borradores Pendientes de Autorización ({len(borradores)})", expanded=False):
            for b in reversed(borradores):
                col_info, col_btn, col_del = st.columns([3, 1, 1])
                col_info.write(f"**{b['docente']}** · Guardado el {b['fecha']} · {len(b['cambios'])} curso(s)")
                if col_btn.button("Cargar y Revisar", key=f"load_borr_{b['id']}"):
                    st.session_state["reprog_propuesta"] = b["cambios"]
                    st.session_state["reprog_borrador_id"] = b["id"]
                    st.rerun()
                if col_del.button("🗑️", key=f"del_borr_{b['id']}"):
                    _eliminar_borrador(b["id"])
                    st.rerun()
            st.markdown("---")

    festivos = _obtener_festivos()
    operativos = [g for g in data if _grupo_incluido(g)]
    pendientes = [g for g in data if not _grupo_incluido(g)]
    
    if pendientes:
        st.info(f"{len(pendientes)} curso(s) pendiente(s) de reprogramación se conservan, pero no participan en esta jornada.")
    if not operativos:
        st.warning("No hay cursos incluidos en la actualización actual.")
        return

    # --- SELECCIÓN INICIAL ---
    with st.container(border=True):
        col_doc, col_curso = st.columns([1, 2])
        with col_doc:
            docentes = sorted({g["hoja"] for g in operativos})
            docente = st.selectbox("Docente", docentes, key="reprog_docente")
        with col_curso:
            cursos = sorted([g for g in operativos if g["hoja"] == docente], key=lambda g: (_a_date(g["inicio"]), g.get("fila", 0)))
            curso = st.selectbox(
                "Curso inicial (la cascada comienza aquí)", cursos,
                format_func=lambda g: f"{g['nombre']} · {_fmt_fecha(g['inicio'])} a {_fmt_fecha(g['fin'])}",
                key="reprog_curso",
            )

    clave = _clave_carril(curso.get("horario", ""))
    carril = [g for g in operativos if g.get("hoja") == curso.get("hoja") and _clave_carril(g.get("horario", "")) == clave]
    carril.sort(key=lambda g: (_a_date(g["inicio"]), int(g.get("fila") or 0)))
    indice = next(i for i, g in enumerate(carril) if g["id"] == curso["id"])
    afectados = carril[indice:]

    st.markdown("### Tarjetas de reprogramación")
    st.caption("Edita las horas o el nombre. El sistema validará los días completos y calculará las fechas hacia abajo.")
    
    cambios = []
    cursor_fin = None
    
    for i, grupo in enumerate(afectados):
        bloques = _extraer_horario(grupo.get("horario", ""))
        horas_por_dia = sum(b["duracion"] for b in bloques) if bloques else 0
        
        with st.container(border=True):
            st.markdown(f"**Curso {i+1}** · Horario: {grupo['horario']}")
            
            c1, c2 = st.columns([2, 1])
            nuevo_nombre = c1.text_input("Nombre del curso", value=grupo["nombre"], key=f"rep_nom_{grupo['id']}")
            nuevas_horas = c2.number_input("Duración (horas)", value=float(grupo["duracion"]), step=1.0, key=f"rep_dur_{grupo['id']}")
            
            if horas_por_dia > 0:
                resto = nuevas_horas % horas_por_dia
                if resto != 0:
                    st.warning(f"⚠️ **{nuevas_horas:g} horas** no completa días enteros. El horario es de **{horas_por_dia:g} h/día**. Faltan **{horas_por_dia - resto:g} horas** para completar otro día.")
                else:
                    st.success(f"✅ **{nuevas_horas:g} horas** equivale a **{int(nuevas_horas/horas_por_dia)} días completos**.")
            
            if i == 0:
                inicio_nuevo = _a_date(grupo["inicio"])
            else:
                dias = sorted({d for b in bloques for d in b["dias"]})
                inicio_nuevo = _siguiente_dia_habil(cursor_fin + timedelta(days=1), dias, festivos) if dias else None
            
            if inicio_nuevo:
                fin_nuevo, _ = _calcular_fecha_fin(inicio_nuevo, nuevas_horas, bloques, festivos)
            else:
                fin_nuevo = None
                
            if fin_nuevo:
                st.info(f"📅 **Inicio:** {_fmt_fecha(inicio_nuevo)} ➔ **Término:** {_fmt_fecha(fin_nuevo)}")
                cursor_fin = fin_nuevo
                
                cambios.append({
                    "id": grupo["id"], "fingerprint": grupo.get("fingerprint"),
                    "hoja": grupo["hoja"], "fila": int(grupo["fila"]),
                    "curso": grupo["nombre"], "horas": float(grupo["duracion"]),
                    "nombre_nuevo": nuevo_nombre, "horas_nuevas": nuevas_horas,
                    "inicio_anterior": grupo["inicio"], "fin_anterior": grupo["fin"],
                    "inicio_nuevo": inicio_nuevo.isoformat(), "fin_nuevo": fin_nuevo.isoformat(),
                    "horario": grupo["horario"],
                    "requiere_pea": nuevo_nombre != grupo["nombre"]
                })
                
                if nuevo_nombre.strip() and nuevo_nombre.strip() != grupo["nombre"]:
                    st.caption("ℹ️ *Al cambiar el nombre, este curso requerirá un PEA nuevo.*")
            else:
                st.error("No se pudo calcular la fecha de término. Revisa el horario.")

    if cambios:
        st.markdown("---")
        
        col_xls, col_draft = st.columns(2)
        with col_xls:
            excel_bytes = _crear_reporte_excel(cambios, docente)
            st.download_button(
                "📊 Descargar Reporte Excel (Para el Docente)",
                data=excel_bytes,
                file_name=f"Borrador_Reprogramacion_{docente.split()[0]}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        with col_draft:
            if st.button("💾 Guardar como Borrador Pendiente", use_container_width=True):
                _guardar_borrador(cambios, docente)
                st.success("Borrador guardado. Puedes cerrar el sistema; aquí seguirá cuando vuelvas.")
                
        st.markdown("<br>", unsafe_allow_html=True)
        st.warning("Al aplicar, se actualizarán el Excel vigente y SQLite de forma PERMANENTE.")
        
        confirmacion = st.checkbox("Confirmo que el docente ya autorizó estos cambios y deseo aplicarlos al sistema.")
        if st.button("✅ Aplicar reprogramación y guardar en Excel", type="primary", use_container_width=True, disabled=not confirmacion, key="reprog_aplicar"):
            try:
                backup, archivo = _actualizar_excel_y_db(cambios)
                st.session_state["reprog_excel"] = archivo.read_bytes()
                st.session_state["reprog_excel_nombre"] = archivo.name
                
                # Si era un borrador, lo borramos al aplicarlo
                if "reprog_borrador_id" in st.session_state:
                    _eliminar_borrador(st.session_state["reprog_borrador_id"])
                    del st.session_state["reprog_borrador_id"]
                    
                st.success(f"Reprogramación aplicada. Respaldo creado: {backup.name}")
                st.download_button(
                    "Descargar Excel Oficial Actualizado",
                    data=st.session_state["reprog_excel"],
                    file_name=st.session_state["reprog_excel_nombre"],
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
            except Exception as exc:
                st.error(f"No se aplicaron los cambios: {exc}")
    elif st.session_state.get("reprog_excel"):
        st.download_button(
            "Descargar Excel Oficial Actualizado",
            data=st.session_state["reprog_excel"],
            file_name=st.session_state.get("reprog_excel_nombre", "PROGRAMACION DE CURSOS.xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

