from pathlib import Path
import re

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

# Reemplazar SOLO la función visual
nueva_ui = """def render_reprogramacion(data, today):
    st.markdown(\"\"\"
    <style>
    .reprog-hero {
        background: var(--atrio-hero-gradient);
        border: 1px solid var(--atrio-borde);
        border-left: 6px solid var(--atrio-neon);
        border-radius: 15px;
        padding: 22px 26px;
        margin-bottom: 20px;
        box-shadow: var(--atrio-sombra);
    }
    .reprog-hero h1 { margin: 0; font-family: Georgia, serif; font-size: 32px; color: var(--atrio-titulo); }
    .reprog-hero p { margin: 5px 0 0; font-family: Georgia, serif; color: var(--atrio-tinta); font-size: 14px; }
    .reprog-eyebrow { font-size: 10px; font-weight: 800; letter-spacing: 1.5px; color: var(--atrio-oro); margin-bottom: 8px; }
    
    .reprog-card { background: var(--atrio-surface); border: 1px solid var(--atrio-borde); border-radius: 12px; padding: 16px; box-shadow: var(--atrio-sombra); margin-bottom: 12px; }
    .reprog-card-title { font-family: Georgia, serif; font-size: 18px; color: var(--atrio-titulo); margin-bottom: 10px; }
    
    .reprog-table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
    .reprog-table th { background: var(--atrio-acento-suave); color: var(--atrio-neon); padding: 10px; text-align: left; border-bottom: 2px solid var(--atrio-neon); }
    .reprog-table td { padding: 10px; border-bottom: 1px solid var(--atrio-borde); color: var(--atrio-tinta); }
    .reprog-table tr:hover { background: var(--atrio-acento-suave); }
    .reprog-arrow { color: var(--atrio-oro); font-weight: bold; margin: 0 5px; }
    .reprog-pea { background: var(--atrio-alerta-bg); color: var(--atrio-alerta); padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: bold; }
    </style>
    
    <div class="reprog-hero">
        <div class="reprog-eyebrow">JEFATURA DE CAPACITACIÓN</div>
        <h1>Reprogramación en cascada</h1>
        <p>Simulación y aplicación por docente y carril horario.</p>
    </div>
    \"\"\", unsafe_allow_html=True)

    festivos = _obtener_festivos()
    operativos = [g for g in data if _grupo_incluido(g)]
    pendientes = [g for g in data if not _grupo_incluido(g)]
    
    if pendientes:
        st.info(f"{len(pendientes)} curso(s) pendiente(s) de reprogramación se conservan, pero no participan en esta jornada.")
    if not operativos:
        st.warning("No hay cursos incluidos en la actualización actual.")
        return

    # --- 1. SELECCIÓN ---
    with st.container(border=True):
        st.markdown('<div class="reprog-card-title">1. Seleccionar docente y curso</div>', unsafe_allow_html=True)
        col_doc, col_curso = st.columns([1, 2])
        with col_doc:
            docentes = sorted({g["hoja"] for g in operativos})
            docente = st.selectbox("Docente", docentes, key="reprog_docente")
        with col_curso:
            cursos = sorted([g for g in operativos if g["hoja"] == docente], key=lambda g: (_a_date(g["inicio"]), g.get("fila", 0)))
            curso = st.selectbox(
                "Curso desde el que inicia la cascada", cursos,
                format_func=lambda g: f"{g['nombre']} · {_fmt_fecha(g['inicio'])} a {_fmt_fecha(g['fin'])}",
                key="reprog_curso",
            )

    clave = _clave_carril(curso.get("horario", ""))
    carril = [g for g in operativos if g.get("hoja") == curso.get("hoja") and _clave_carril(g.get("horario", "")) == clave]
    carril.sort(key=lambda g: (_a_date(g["inicio"]), int(g.get("fila") or 0)))
    indice = next(i for i, g in enumerate(carril) if g["id"] == curso["id"])
    afectados = carril[indice:]

    # --- 2. EDICIÓN ---
    with st.container(border=True):
        st.markdown('<div class="reprog-card-title">2. Editar cursos</div>', unsafe_allow_html=True)
        
        st.markdown(f"**Curso inicial:** {curso['nombre']} ({curso['horario']})")
        nueva_fin = st.date_input("Nueva fecha de término del curso seleccionado", value=_a_date(curso["fin"]), key="reprog_nueva_fin")
        
        if nueva_fin.weekday() == 6:
            st.warning("⚠️ La fecha elegida cae en domingo. El siguiente curso iniciará el día hábil posterior.")
        if nueva_fin in festivos:
            st.warning("⚠️ La fecha elegida cae en un día festivo. El siguiente curso iniciará el día hábil posterior.")

        subsecuentes_mods = {}
        if len(afectados) > 1:
            st.markdown("---")
            st.markdown("**Cursos subsecuentes en el carril** (puedes ajustar nombre y duración)")
            for g in afectados[1:]:
                with st.expander(f"{g['nombre']} ({_fmt_fecha(g['inicio'])} a {_fmt_fecha(g['fin'])})"):
                    c1, c2 = st.columns([2, 1])
                    nuevo_nombre = c1.text_input("Nombre del curso", value=g["nombre"], key=f"mod_nom_{g['id']}")
                    nueva_dur = c2.number_input("Duración (horas)", value=float(g["duracion"]), step=1.0, key=f"mod_dur_{g['id']}")
                    subsecuentes_mods[g["id"]] = {"nombre": nuevo_nombre, "duracion": nueva_dur}
                    if nuevo_nombre.strip() and nuevo_nombre.strip() != g["nombre"]:
                        st.info("ℹ️ Al cambiar el nombre, este curso requerirá un **PEA nuevo**.")

    if st.button("Simular reprogramación", type="primary", use_container_width=True):
        try:
            cambios = _planificar_cascada(data, curso["id"], nueva_fin, subsecuentes_mods, festivos)
            st.session_state["reprog_propuesta"] = cambios
            st.session_state["reprog_origen"] = curso["id"]
        except Exception as exc:
            st.session_state.pop("reprog_propuesta", None)
            st.error(str(exc))

    cambios = st.session_state.get("reprog_propuesta", [])
    if cambios and st.session_state.get("reprog_origen") != curso["id"]:
        st.info("La selección cambió después de la simulación. Vuelve a simular antes de aplicar.")
        cambios = []

    # --- 3. RESULTADOS ---
    if cambios:
        with st.container(border=True):
            st.markdown('<div class="reprog-card-title">3. Resultado de la simulación</div>', unsafe_allow_html=True)
            st.caption(f"{len(cambios)} curso(s) incluidos en la cascada. Los grupos pendientes y otros carriles quedan intactos.")
            
            # Construir tabla HTML elegante
            html_table = '<table class="reprog-table"><thead><tr>'
            html_table += '<th>Curso</th><th>Horas</th><th>Inicio Anterior</th><th>Nuevo Inicio</th><th>Término Anterior</th><th>Nuevo Término</th><th>PEA Nuevo</th>'
            html_table += '</tr></thead><tbody>'
            
            for c in cambios:
                pea_badge = '<span class="reprog-pea">SÍ</span>' if c.get("requiere_pea") else 'No'
                html_table += f'''<tr>
                    <td><strong>{c["nombre_nuevo"]}</strong></td>
                    <td>{c["horas_nuevas"]:g}</td>
                    <td>{_fmt_fecha(c["inicio_anterior"])}</td>
                    <td><span class="reprog-arrow">➔</span> <strong>{_fmt_fecha(c["inicio_nuevo"])}</strong></td>
                    <td>{_fmt_fecha(c["fin_anterior"])}</td>
                    <td><span class="reprog-arrow">➔</span> <strong>{_fmt_fecha(c["fin_nuevo"])}</strong></td>
                    <td>{pea_badge}</td>
                </tr>'''
            html_table += '</tbody></table>'
            st.markdown(html_table, unsafe_allow_html=True)
            
            st.warning("Al aplicar, se actualizarán el Excel vigente y SQLite. Se conservarán los identificadores y documentos existentes.")
            
            if st.button("Aplicar reprogramación y guardar", type="primary", use_container_width=True, key="reprog_aplicar"):
                try:
                    backup, archivo = _actualizar_excel_y_db(cambios)
                    st.session_state["reprog_excel"] = archivo.read_bytes()
                    st.session_state["reprog_excel_nombre"] = archivo.name
                    st.session_state.pop("reprog_propuesta", None)
                    st.success(f"Reprogramación aplicada. Respaldo creado: {backup.name}")
                    st.download_button(
                        "Descargar programación actualizada",
                        data=st.session_state["reprog_excel"],
                        file_name=st.session_state["reprog_excel_nombre"],
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(f"No se aplicaron los cambios: {exc}")
    elif st.session_state.get("reprog_excel"):
        st.download_button(
            "Descargar programación actualizada",
            data=st.session_state["reprog_excel"],
            file_name=st.session_state.get("reprog_excel_nombre", "PROGRAMACION DE CURSOS.xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
"""

# Reemplazar la función
pattern = re.compile(r'def render_reprogramacion\(data, today\):.*?(?=\Z|\ndef )', re.DOTALL)
txt = pattern.sub(nueva_ui + '\n', txt)

p.write_text(txt, encoding="utf-8")
print("OK: ¡Diseño visual Premium aplicado a Reprogramación!")
