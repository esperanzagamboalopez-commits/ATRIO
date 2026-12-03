from pathlib import Path
import re

print("=== 1. ARREGLANDO EL MOTOR DE GENERACIÓN (centro.py) ===")
p_centro = Path("centro.py")
txt_centro = p_centro.read_text(encoding="utf-8")

# Buscar el bloque de generación de contenido y reemplazarlo por uno limpio
# Usamos una expresión regular que atrape desde "if academic is not None:" hasta "motor.contenido_ia"
patron = r"  if academic is not None:.*?content = motor\.contenido_ia\(course,RES,mode\)"
nuevo_bloque = """  if academic is not None:
      content = academic
  else:
      # FORZAR EL MODELO 2.5 Y LIMITAR REINTENTOS
      os.environ['GEMINI_MODELO'] = 'gemini-2.5-flash'
      os.environ['GEMINI_MAX_INTENTOS'] = '2'
      content = motor.contenido_ia(course,RES,mode)"""

if re.search(patron, txt_centro, flags=re.DOTALL):
    txt_centro = re.sub(patron, nuevo_bloque, txt_centro, flags=re.DOTALL)
    p_centro.write_text(txt_centro, encoding="utf-8")
    print("✅ centro.py limpio. Ahora usará solo gemini-2.5-flash (máximo 2 intentos).")
else:
    print("⚠️ Aviso: No se encontró el bloque exacto en centro.py, pero continuamos.")


print("\n=== 2. REESCRIBIENDO LA LISTA DE ASISTENCIA (acm_asistencia.py) ===")
nuevo_asistencia = '''# -*- coding: utf-8 -*-
import streamlit as st
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from datetime import date
from calendar import monthrange
from io import BytesIO
import json
import re
import centro as C

MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre')
DIAS = {'lunes': 0, 'martes': 1, 'miercoles': 2, 'jueves': 3, 'viernes': 4, 'sabado': 5, 'domingo': 6}

def _es_acm(g):
    t = ' '.join(str(g.get(k, '') or '') for k in ('modalidad', 'subtipo', 'observaciones', 'nombre')).lower()
    return bool(re.search(r'acm|acci[oó]n m[oó]vil', t))

def _generar_excel(grupo, mes, anio, quincena, institucion, sede):
    wb = Workbook()
    ws = wb.active
    ws.title = f"Q{quincena} {MESES[mes-1].capitalize()}"
    ws.sheet_view.showGridLines = False
    
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 40

    ws.merge_cells('A1:D1')
    ws['A1'] = "CENTRO DE CAPACITACION PARA EL TRABAJO INDUSTRIAL No.31\\nFORMATO DE CONTROL DE ASISTENCIA DE ACCION MOVIL"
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

    for i, h in enumerate(["DIA", "ENTRADA", "SALIDA", "OBSERVACIONES"], 1):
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
        inicio, fin = date(anio, mes, 1), date(anio, mes, 15)
    else:
        inicio, fin = date(anio, mes, 16), date(anio, mes, monthrange(anio, mes)[1])

    dias_semana = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO"]
    horario_str = grupo.get('horario', '').upper()
    dias_clase = [i for i, d in enumerate(dias_semana) if d in horario_str]
    fecha_inicio = date.fromisoformat(grupo['inicio'][:10])
    fecha_fin = date.fromisoformat(grupo['fin'][:10])

    row = 15
    for i in range(inicio.day, fin.day + 1):
        f = date(anio, mes, i)
        idx = f.weekday()
        dia = dias_semana[idx]
        
        ws.cell(row, 1, f.isoformat()).font = Font(name='Arial', size=10)
        obs, ent, sal = "", dia, dia

        if f in festivos:
            ent, sal, obs = "SUSPENSIÓN", "SUSPENSIÓN", "SUSPENSIÓN"
        elif idx >= 5:
            obs = "FIN DE SEMANA"
        elif f < fecha_inicio:
            obs = "SIN CURSO INICIADO"
        elif f > fecha_fin:
            obs = "CURSO CONCLUIDO"
        elif idx in dias_clase:
            ent, sal, obs = "", "", ""
        else:
            obs = "DÍA OCUPADO EN OTRO CURSO"

        ws.cell(row, 2, ent).font = Font(name='Arial', size=10)
        ws.cell(row, 3, sal).font = Font(name='Arial', size=10)
        ws.cell(row, 4, obs).font = Font(name='Arial', size=10)
        row += 1

    row += 2
    ws.cell(row, 1, "OSCAR DISCOMPS CRUZ").font = Font(name='Arial', size=10, bold=True)
    ws.cell(row, 4, "LILA INURRETA FERNANDEZ").font = Font(name='Arial', size=10, bold=True)
    ws.cell(row+1, 1, "COORDINADOR DEL TEBAEV").font = Font(name='Arial', size=8)
    ws.cell(row+1, 4, "RESPONSABLE DE LAS FUNCIONES").font = Font(name='Arial', size=8)

    out = BytesIO()
    wb.save(out)
    return out.getvalue()

def panel_listas(groups, C):
    st.markdown("### Control de Asistencia Docente (Quincenal)")
    st.caption("Genera el formato oficial de asistencia para el docente (entradas, salidas y observaciones).")
    
    mobile_groups = [g for g in groups if _es_acm(g)]
    if not mobile_groups:
        st.info('No hay grupos ACM disponibles en Programación.')
        return

    col1, col2 = st.columns(2)
    docente = col1.selectbox('Docente', sorted({g.get('hoja', '') for g in mobile_groups}))
    grupos_docente = [g for g in mobile_groups if g.get('hoja') == docente]
    curso = col2.selectbox('Curso', grupos_docente, format_func=lambda g: g.get('nombre', ''))

    col3, col4, col5 = st.columns(3)
    inst = col3.text_input("Institución", value="TELEBACHILLERATO CALZADAS KM 14")
    sede = col4.text_input("Sede", value=curso.get('aula', 'CECATI 31'))
    quincena = col5.selectbox("Quincena", [1, 2], format_func=lambda x: "1era (1-15)" if x==1 else "2da (16-Fin)")

    fecha_ref = date.fromisoformat(curso['inicio'][:10])
    
    if st.button("Generar Excel Quincenal", type="primary"):
        try:
            excel_bytes = _generar_excel(curso, fecha_ref.month, fecha_ref.year, quincena, inst, sede)
            st.success("¡Excel generado con éxito!")
            st.download_button(
                "⬇️ Descargar Excel de Asistencia",
                data=excel_bytes,
                file_name=f"Asistencia_{curso.get('hoja', 'Docente')}_Q{quincena}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"Error al generar: {e}")
'''
Path("acm_asistencia.py").write_text(nuevo_asistencia, encoding="utf-8")
print("✅ acm_asistencia.py reescrito al 100%. Ya no depende de SISAE, solo del Excel quincenal.")
