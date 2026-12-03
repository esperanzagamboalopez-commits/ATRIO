from pathlib import Path
import re

p = Path("acm_asistencia.py")
if not p.exists():
    print("ERROR: No se encontró acm_asistencia.py")
    exit(1)

txt = p.read_text(encoding="utf-8")

# Buscar los límites de la función _panel_generar
start_marker = "def _panel_generar(groups, C):"
end_marker = "def _panel_guardadas(C):"

start_idx = txt.find(start_marker)
end_idx = txt.find(end_marker)

if start_idx == -1 or end_idx == -1:
    print("ERROR: No se encontraron los marcadores de las funciones en el archivo.")
    exit(1)

# Extraer el código original de la lista de alumnos (desde el inicio de _panel_generar hasta antes de _panel_guardadas)
original_panel = txt[start_idx:end_idx]

# Renombrar la función original a _panel_alumnos y ajustar su indentación
original_panel = original_panel.replace("def _panel_generar(groups, C):", "def _panel_alumnos(mobile_groups, C):")
# Reemplazar la línea que filtra los grupos por la variable que le pasaremos
original_panel = re.sub(r"    mobile_groups = \[g for g in groups if _es_acm\(g\)\]\n", "", original_panel)
original_panel = re.sub(r"    if not mobile_groups:.*?return\n", "", original_panel, flags=re.DOTALL)

# Función nueva para el formato Quincenal
quincenal_func = '''
def _crear_formato_quincenal(grupo, anio, mes, quincena, sede, institucion):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment
    from calendar import monthrange
    from datetime import date
    import json

    wb = Workbook()
    ws = wb.active
    ws.title = f"Q{quincena} {MESES[mes-1].capitalize()}"
    ws.sheet_view.showGridLines = False

    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 40

    ws.merge_cells('A1:D1')
    ws['A1'] = "CENTRO DE CAPACITACION PARA EL TRABAJO INDUSTRIAL No.31\\nFORMATO  DE  CONTROL  DE  ASISTENCIA  DE ACCION MOVIL"
    ws['A1'].font = Font(name='Arial', size=11, bold=True)
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.row_dimensions[1].height = 35

    ws['A4'] = "CICLO ESCOLAR:   2026 - 2027"
    ws['A4'].font = Font(name='Arial', size=10, bold=True)

    ws['A6'] = f"NOMBRE DEL INSTRUCTOR:  {grupo.get('hoja', '')}"
    ws['A6'].font = Font(name='Arial', size=10, bold=True)
    ws['D6'] = f"QUINCENA: {'1°' if quincena == 1 else '2°'} DE {MESES[mes-1].upper()}"
    ws['D6'].font = Font(name='Arial', size=10, bold=True)

    ws['A8'] = f"LUGAR DE ASIGNACIÓN: {sede.upper()}"
    ws['A8'].font = Font(name='Arial', size=10, bold=True)
    ws['D8'] = f"DURACIÓN: {grupo.get('inicio')} AL {grupo.get('fin')}"
    ws['D8'].font = Font(name='Arial', size=10)

    ws['A10'] = f"NOMBRE DEL CURSO:    {grupo.get('nombre', '').upper()}"
    ws['A10'].font = Font(name='Arial', size=10, bold=True)
    ws['D10'] = f"HORARIO: {grupo.get('horario', '').upper()}"
    ws['D10'].font = Font(name='Arial', size=10)

    headers = ["DIA", "ENTRADA", "SALIDA", "OBSERVACIONES"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(14, i, h)
        cell.font = Font(name='Arial', size=10, bold=True)

    festivos = set()
    try:
        ruta = C.ruta_dias_sin_clase()
        if ruta and ruta.exists():
            festivos = {date.fromisoformat(x) for x in json.loads(ruta.read_text(encoding='utf-8'))}
    except Exception:
        pass

    if quincena == 1:
        inicio = date(anio, mes, 1)
        fin = date(anio, mes, 15)
    else:
        ultimo = monthrange(anio, mes)[1]
        inicio = date(anio, mes, 16)
        fin = date(anio, mes, ultimo)

    dias_semana = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO"]
    
    horario_str = grupo.get('horario', '').upper()
    dias_clase = [i for i, d in enumerate(dias_semana) if d in horario_str]

    fecha_inicio = date.fromisoformat(grupo['inicio'][:10])
    fecha_fin = date.fromisoformat(grupo['fin'][:10])

    row = 15
    for i in range(inicio.day, fin.day + 1):
        fecha = date(anio, mes, i)
        idx_dia = fecha.weekday()
        dia_nombre = dias_semana[idx_dia]
        
        ws.cell(row, 1, fecha.isoformat()).font = Font(name='Arial', size=10)
        
        obs = ""
        entrada = dia_nombre
        salida = dia_nombre

        if fecha in festivos:
            entrada = "SUSPENSIÓN"
            salida = "SUSPENSIÓN"
            obs = "SUSPENSIÓN"
        elif idx_dia >= 5:
            obs = "FIN DE SEMANA"
        elif fecha < fecha_inicio:
            obs = "SIN CURSO INICIADO"
        elif fecha > fecha_fin:
            obs = "CURSO CONCLUIDO"
        elif idx_dia in dias_clase:
            entrada = ""
            salida = ""
            obs = ""
        else:
            obs = "DÍA OCUPADO EN OTRO CURSO"

        ws.cell(row, 2, entrada).font = Font(name='Arial', size=10)
        ws.cell(row, 3, salida).font = Font(name='Arial', size=10)
        ws.cell(row, 4, obs).font = Font(name='Arial', size=10)
        
        row += 1

    row += 2
    ws.cell(row, 1, "OSCAR DISCOMPS CRUZ").font = Font(name='Arial', size=10, bold=True)
    ws.cell(row, 4, "LILA INURRETA FERNANDEZ").font = Font(name='Arial', size=10, bold=True)
    ws.cell(row+1, 1, "COORDINADOR DEL TEBAEV CALZADAS KM 14").font = Font(name='Arial', size=8)
    ws.cell(row+1, 4, "RESPONSABLE DE LAS FUNCIONES DE LA DIRECCION DEL CECATI No. 31").font = Font(name='Arial', size=8)

    from io import BytesIO
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def _panel_quincenal(mobile_groups, C):
    st.markdown('#### Control de Asistencia Docente (Quincenal)')
    st.caption("Genera el formato oficial de asistencia para el docente (entradas, salidas y observaciones).")
    
    teacher = st.selectbox('Docente', sorted({g.get('hoja', '') for g in mobile_groups}), key='acm_doc_q')
    teacher_groups = [g for g in mobile_groups if g.get('hoja') == teacher]
    selected_group = st.selectbox('Curso ACM', teacher_groups, format_func=lambda g: f"{g.get('nombre')} · {g.get('inicio')} a {g.get('fin')}", key='acm_grupo_q')
    
    meses = _meses_del_grupo(selected_group)
    month_labels = {f"{MESES[m-1].capitalize()} {y}": (y, m) for y, m in meses}
    mes_label = st.selectbox("Mes", list(month_labels.keys()), key='acm_mes_q')
    year, month = month_labels[mes_label]
    
    quincena = st.radio("Quincena", [1, 2], format_func=lambda x: "1era (1 al 15)" if x==1 else "2da (16 al fin de mes)", horizontal=True, key='acm_q')
    
    col1, col2 = st.columns(2)
    institucion = col1.text_input("Institución receptora", value="TELEBACHILLERATO CALZADAS KM 14", key='acm_inst_q')
    sede = col2.text_input("Sede de impartición", value=selected_group.get('aula', 'CECATI 31'), key='acm_sede_q')
    
    if st.button("Generar Formato Quincenal", type="primary", key='acm_gen_q'):
        try:
            content = _crear_formato_quincenal(selected_group, year, month, quincena, sede, institucion)
            stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"Control_Asistencia_Q{quincena}_{month}_{year}_{stamp}.xlsx"
            
            output_dir = C.OUT / 'acm_asistencia'
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / filename
            output_path.write_bytes(content)
            
            st.session_state['acm_q_file'] = content
            st.session_state['acm_q_filename'] = filename
            st.success("Formato quincenal generado correctamente.")
        except Exception as e:
            st.error(f"Error al generar el formato: {e}")
            
    if 'acm_q_file' in st.session_state:
        st.download_button(
            "Descargar Excel Quincenal",
            data=st.session_state['acm_q_file'],
            file_name=st.session_state['acm_q_filename'],
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )


def _panel_generar(groups, C):
    mobile_groups = [g for g in groups if _es_acm(g)]
    if not mobile_groups:
        st.info('No se identificaron grupos ACM en Programación.')
        return

    opcion = st.radio(
        "Selecciona el tipo de documento a generar:",
        ["Control de Asistencia Docente (Quincenal)", "Lista de Alumnos (Mensual - SISAE)"],
        horizontal=True,
        key="acm_tipo_doc"
    )

    if opcion == "Control de Asistencia Docente (Quincenal)":
        _panel_quincenal(mobile_groups, C)
    else:
        _panel_alumnos(mobile_groups, C)


'''

# Ensamblar el archivo final
nuevo_txt = txt[:start_idx] + quincenal_func + original_panel + "\n\n" + txt[end_idx:]

p.write_text(nuevo_txt, encoding="utf-8")
print("OK: ¡El módulo ha sido reestructurado! Ahora verás un selector arriba para elegir el tipo de lista.")
