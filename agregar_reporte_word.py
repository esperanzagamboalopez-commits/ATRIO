from pathlib import Path
import re

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

# 1. AGREGAR LA FUNCIÓN PARA CREAR EL WORD
funcion_word = """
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
    r = h.add_run('CENTRO DE CAPACITACIÓN PARA EL TRABAJO INDUSTRIAL N.º 31\\nJEFATURA DE CAPACITACIÓN')
    r.bold = True
    r.font.size = Pt(12)
    
    # Título
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run('\\nREPORTE DE SIMULACIÓN DE REPROGRAMACIÓN\\n')
    r.bold = True
    r.font.size = Pt(14)
    
    doc.add_paragraph(f'Docente: {docente}')
    doc.add_paragraph(f'Fecha de emisión: {datetime.now().strftime("%d/%m/%Y")}')
    doc.add_paragraph('A continuación, se presentan los ajustes de fechas y horas propuestos para su revisión. Estos cambios NO se han aplicado al sistema oficial todavía.\\n')
    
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
        doc.add_paragraph('\\n(*) El cambio de nombre requiere la elaboración de un nuevo PEA.')
        
    doc.add_paragraph('\\n\\n')
    
    # Firmas
    f1 = doc.add_paragraph()
    f1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    f1.add_run('________________________________________\\nFirma de conformidad del Docente')
    
    doc.add_paragraph('\\n\\n')
    
    f2 = doc.add_paragraph()
    f2.alignment = WD_ALIGN_PARAGRAPH.LEFT
    f2.add_run('________________________________________\\nJefatura de Capacitación')
    
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()

"""

# Insertar la función antes de render_reprogramacion
if "_crear_reporte_word" not in txt:
    txt = txt.replace("def render_reprogramacion(data, today):", funcion_word + "def render_reprogramacion(data, today):")

# 2. AGREGAR EL BOTÓN EN LA INTERFAZ
old_buttons = """        if st.button("Aplicar reprogramación y guardar", type="primary", use_container_width=True, key="reprog_aplicar"):"""
new_buttons = """        col_dl, col_btn = st.columns([1, 1])
        with col_dl:
            reporte_bytes = _crear_reporte_word(cambios, docente)
            st.download_button(
                "📄 Descargar Reporte para el Docente",
                data=reporte_bytes,
                file_name=f"Reporte_Reprogramacion_{docente.split()[0]}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )
        with col_btn:
            if st.button("✅ Aplicar y guardar en Excel", type="primary", use_container_width=True, key="reprog_aplicar"):"""

txt = txt.replace(old_buttons, new_buttons)

p.write_text(txt, encoding="utf-8")
print("OK: ¡Botón de reporte Word agregado! Ahora puedes descargar la simulación antes de aplicar.")
