from pathlib import Path
import re

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

# 1. Agregar funciones para Excel y Borradores
funciones_extra = """
def _crear_reporte_excel(cambios, docente):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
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

# 2. Nueva Interfaz con Excel y Borradores
nueva_ui = """def render_reprogramacion(data, today):
    st.markdown(\"\"\"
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
    \"\"\", unsafe_allow_html=True)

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
"""

# Reemplazar la función UI
pattern = re.compile(r'def render_reprogramacion\(data, today\):.*?(?=\Z|\ndef )', re.DOTALL)
txt = pattern.sub(nueva_ui + '\n', txt)

# Insertar las funciones extra si no existen
if "_crear_reporte_excel" not in txt:
    txt = txt.replace("def render_reprogramacion(data, today):", funciones_extra + "def render_reprogramacion(data, today):")

p.write_text(txt, encoding="utf-8")
print("OK: ¡Sistema de Excel y Borradores aplicado con éxito!")
