from pathlib import Path
import re

p = Path("acm_asistencia.py")
if not p.exists():
    print("ERROR: No se encontró acm_asistencia.py")
    exit(1)

txt = p.read_text(encoding="utf-8")

# 1. Inyectar la función para crear el Excel quincenal
nueva_funcion = """
def _crear_formato_quincenal(grupo, anio, mes, quincena, sede, institucion, theme_config=None):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from calendar import monthrange
    from datetime import date
    import json

    wb = Workbook()
    ws = wb.active
    ws.title = f"Q{quincena} {MESES[mes-1].capitalize()}"
    
    # Configurar hoja
    ws.sheet_view.showGridLines = False
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 18
    ws.column_dimensions['C'].width = 18
    ws.column_dimensions['D'].width = 40
    for col in ['E','F','G','H','I','J']:
        ws.column_dimensions[col].width = 10

    # Encabezados
    ws.merge_cells('A1:J1')
    ws['A1'] = "CENTRO DE CAPACITACION PARA EL TRABAJO INDUSTRIAL No.31\\nFORMATO DE CONTROL DE ASISTENCIA DE ACCION MOVIL"
    ws['A1'].font = Font(name='Arial', size=11, bold=True)
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.row_dimensions[1].height = 35

    ws['A4'] = "CICLO ESCOLAR:"
    ws.merge_cells('A4:C4')
    ws['A4'] = "CICLO ESCOLAR: 2026 - 2027"
    ws['A4'].font = Font(name='Arial', size=10, bold=True)

    ws['A6'] = f"NOMBRE DEL INSTRUCTOR: {grupo.get('hoja', '')}"
    ws['D6'] = f"QUINCENA: {'1°' if quincena == 1 else '2°'} DE {MESES[mes-1].upper()}"
    ws['D6'].font = Font(name='Arial', size=10, bold=True)

    ws['A8'] = f"LUGAR DE ASIGNACIÓN: {sede}"
    ws['D8'] = f"DURACIÓN: {grupo.get('inicio')} AL {grupo.get('fin')}"
    ws['D8'].font = Font(name='Arial', size=10)

    ws['A10'] = f"NOMBRE DEL CURSO: {grupo.get('nombre', '')}"
    ws['D10'] = f"HORARIO: {grupo.get('horario', '')}"
    ws['D10'].font = Font(name='Arial', size=10)

    # Tabla
    headers = ["DIA", "ENTRADA", "SALIDA", "OBSERVACIONES"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(14, i, h)
        cell.font = Font(name='Arial', size=10, bold=True)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = Border(bottom=Side(style='thin'), top=Side(style='thin'), left=Side(style='thin'), right=Side(style='thin'))

    # Días inhábiles
    festivos = set()
    try:
        ruta = C.ruta_dias_sin_clase()
        if ruta and ruta.exists():
            festivos = {date.fromisoformat(x) for x in json.loads(ruta.read_text(encoding='utf-8'))}
    except Exception:
        pass

    # Determinar el rango de la quincena
    if quincena == 1:
        inicio = date(anio, mes, 1)
        fin = date(anio, mes, 15)
    else:
        ultimo_dia = monthrange(anio, mes)[1]
        inicio = date(anio, mes, 16)
        fin = date(anio, mes, ultimo_dia)

    row = 15
    dias_semana = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO"]
    
    # Extraer los días en que el docente da clase (ej. JUEVES)
    horario_str = grupo.get('horario', '').upper()
    dias_clase = [i for i, d in enumerate(dias_semana) if d in horario_str]

    for i in range(inicio.day, fin.day + 1):
        fecha = date(anio, mes, i)
        dia_semana = fecha.weekday()
        
        ws.cell(row, 1, fecha.isoformat())
        ws.cell(row, 2, dias_semana[dia_semana])
        ws.cell(row, 3, dias_semana[dia_semana])
        
        obs = ""
        if fecha in festivos or fecha.weekday() == 6:
            ws.cell(row, 2, "SUSPENSIÓN" if fecha in festivos else "DOMINGO")
            ws.cell(row, 3, "SUSPENSIÓN" if fecha in festivos else "DOMINGO")
            obs = "FESTIVO" if fecha in festivos else "FIN DE SEMANA"
        elif fecha < date.fromisoformat(grupo['inicio']):
            obs = "SIN CURSO INICIADO"
        elif fecha > date.fromisoformat(grupo['fin']):
            obs = "CURSO CONCLUIDO"
        elif dia_semana not in dias_clase:
            obs = "DÍA OCUPADO EN OTRO CURSO"
            ws.cell(row, 2, dias_semana[dia_semana])
            ws.cell(row, 3, dias_semana[dia_semana])
            
        ws.cell(row, 4, obs)
        
        for col in range(1, 5):
            ws.cell(row, col).font = Font(name='Arial', size=9)
            ws.cell(row, col).alignment = Alignment(horizontal='left', vertical='center')
            
        row += 1

    # Firmas
    row += 3
    ws.cell(row, 1, "OSCAR DISCOMPS CRUZ")
    ws.cell(row, 4, "LILA INURRETA FERNANDEZ")
    ws.cell(row+1, 1, "COORDINADOR DEL TEBAEV")
    ws.cell(row+1, 4, "RESPONSABLE DE LAS FUNCIONES DE LA DIRECCION")
    for col in [1, 4]:
        ws.cell(row, col).font = Font(name='Arial', size=10, bold=True)
        ws.cell(row+1, col).font = Font(name='Arial', size=8)

    from io import BytesIO
    out = BytesIO()
    wb.save(out)
    return out.getvalue()

"""

# Insertar la función
if "_crear_formato_quincenal" not in txt:
    txt = txt.replace("def _panel_generar(groups, C):", nueva_funcion + "def _panel_generar(groups, C):")

# 2. Modificar el panel para dar la opción
old_start = 'def _panel_generar(groups, C):\n    mobile_groups = [g for g in groups if _es_acm(g)]'
new_start = '''def _panel_generar(groups, C):
    mobile_groups = [g for g in groups if _es_acm(g)]
    if not mobile_groups:
        st.info('No se identificaron grupos ACM en Programación.')
        return
        
    formato = st.radio("Tipo de documento a generar:", ["Lista de alumnos (SISAE)", "Control de Asistencia Docente (Quincenal)"], horizontal=True)
    
    if formato == "Control de Asistencia Docente (Quincenal)":
        teacher = st.selectbox('Docente', sorted({g.get('hoja', '') for g in mobile_groups}), key='acm_doc_q')
        teacher_groups = [g for g in mobile_groups if g.get('hoja') == teacher]
        selected_group = st.selectbox('Curso ACM', teacher_groups, format_func=lambda g: g.get('nombre', 'Curso'), key='acm_grupo_q')
        
        meses = _meses_del_grupo(selected_group)
        mes_label = st.selectbox("Mes", [f"{MESES[m-1].capitalize()} {y}" for y,m in meses], key='acm_mes_q')
        idx = [f"{MESES[m-1].capitalize()} {y}" for y,m in meses].index(mes_label)
        year, month = meses[idx]
        
        quincena = st.radio("Quincena", [1, 2], format_func=lambda x: "1era (1 al 15)" if x==1 else "2da (16 al fin de mes)", horizontal=True, key='acm_q')
        
        institucion = st.text_input("Institución receptora", value="TELEBACHILLERATO CALZADAS KM 14", key='acm_inst_q')
        sede = st.text_input("Sede", value=selected_group.get('aula', 'CECATI 31'), key='acm_sede_q')
        
        if st.button("Generar Formato Quincenal", type="primary", key='acm_gen_q'):
            try:
                content = _crear_formato_quincenal(selected_group, year, month, quincena, sede, institucion)
                st.session_state['acm_q_file'] = content
                st.success("Formato generado correctamente.")
            except Exception as e:
                st.error(f"Error: {e}")
                
        if 'acm_q_file' in st.session_state:
            st.download_button("Descargar Excel Quincenal", st.session_state['acm_q_file'], file_name=f"Control_Asistencia_Q{quincena}_{month}_{year}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        return
'''

txt = txt.replace(old_start, new_start)
p.write_text(txt, encoding="utf-8")
print("OK: ¡Opción de Formato Quincenal inyectada en acm_asistencia.py!")
