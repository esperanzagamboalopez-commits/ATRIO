from pathlib import Path

contenido = '''# -*- coding: utf-8 -*-
import streamlit as st
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from datetime import date, datetime
from calendar import monthrange
from io import BytesIO
import json
import unicodedata
import re
import centro as C

def _es_acm(group: dict) -> bool:
    fields = ('modalidad', 'subtipo', 'tipo_accion', 'observaciones', 'aula', 'nombre')
    source = ' '.join(str(group.get(k, '') or '') for k in fields)
    return bool(re.search(r'(?<![a-z])acm(?![a-z])|acci[oó]n(?:es)? m[oó]vil(?:es)?', source, re.I))

def _crear_formato_quincenal(grupo, anio, mes, quincena, sede, institucion):
    MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre')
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

    out = BytesIO()
    wb.save(out)
    return out.getvalue()

def panel_listas(groups, C):
    st.error("🔥 SI VES ESTE MENSAJE ROJO, SIGNIFICA QUE EL ARCHIVO SÍ SE ACTUALIZÓ CORRECTAMENTE 🔥")
    st.markdown("### Listas de asistencia ACM")
    
    mobile_groups = [g for g in groups if _es_acm(g)]
    if not mobile_groups:
        st.info('No se identificaron grupos ACM en Programación.')
        return

    opcion = st.radio(
        "Selecciona el tipo de documento a generar:",
        ["Control de Asistencia Docente (Quincenal)", "Lista de Alumnos (Mensual - SISAE)"],
        horizontal=True,
        key="acm_tipo_doc_magico"
    )

    if opcion == "Control de Asistencia Docente (Quincenal)":
        st.markdown('#### Configurar Formato Quincenal')
        teacher = st.selectbox('Docente', sorted({g.get('hoja', '') for g in mobile_groups}), key='acm_doc_q')
        teacher_groups = [g for g in mobile_groups if g.get('hoja') == teacher]
        selected_group = st.selectbox('Curso ACM', teacher_groups, format_func=lambda g: f"{g.get('nombre')} · {g.get('inicio')} a {g.get('fin')}", key='acm_grupo_q')
        
        col1, col2 = st.columns(2)
        institucion = col1.text_input("Institución receptora", value="TELEBACHILLERATO CALZADAS KM 14", key='acm_inst_q')
        sede = col2.text_input("Sede de impartición", value=selected_group.get('aula', 'CECATI 31'), key='acm_sede_q')
        
        anio = date.fromisoformat(selected_group['inicio'][:10]).year
        mes = date.fromisoformat(selected_group['inicio'][:10]).month
        quincena = st.radio("Quincena", [1, 2], format_func=lambda x: "1era (1 al 15)" if x==1 else "2da (16 al fin de mes)", horizontal=True, key='acm_q')
        
        if st.button("Generar Formato Quincenal", type="primary", key='acm_gen_q'):
            try:
                content = _crear_formato_quincenal(selected_group, anio, mes, quincena, sede, institucion)
                st.session_state['acm_q_file'] = content
                st.session_state['acm_q_filename'] = f"Control_Asistencia_Q{quincena}_{mes}_{anio}.xlsx"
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
    else:
        st.warning("La generación de listas de alumnos requiere el padrón de SISAE, el cual no está disponible en este momento.")
'''

p = Path("acm_asistencia.py")
p.write_text(contenido, encoding="utf-8")
print("OK: Archivo acm_asistencia.py reescrito con el LETRERO ROJO de prueba.")
