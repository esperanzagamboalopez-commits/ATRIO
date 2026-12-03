from pathlib import Path
import re

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

# Reemplazar SOLO la función visual con el nuevo diseño de tarjetas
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
        <p>Ajusta horas y nombres en las tarjetas. Las fechas se recalculan en tiempo real.</p>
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
            
            # VALIDACIÓN DE HORAS EN TIEMPO REAL
            if horas_por_dia > 0:
                resto = nuevas_horas % horas_por_dia
                if resto != 0:
                    st.warning(f"⚠️ **{nuevas_horas:g} horas** no completa días enteros. El horario es de **{horas_por_dia:g} h/día**. Faltan **{horas_por_dia - resto:g} horas** para completar otro día.")
                else:
                    st.success(f"✅ **{nuevas_horas:g} horas** equivale a **{int(nuevas_horas/horas_por_dia)} días completos**.")
            
            # CÁLCULO DE FECHAS EN CASCADA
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
                
                # Guardamos los cambios en la lista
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
        st.warning("Al aplicar, se actualizarán el Excel vigente y SQLite. Se conservarán los identificadores y documentos existentes.")
        
        if st.button("Aplicar reprogramación y guardar", type="primary", use_container_width=True, key="reprog_aplicar"):
            try:
                backup, archivo = _actualizar_excel_y_db(cambios)
                st.session_state["reprog_excel"] = archivo.read_bytes()
                st.session_state["reprog_excel_nombre"] = archivo.name
                st.success(f"Reprogramación aplicada. Respaldo creado: {backup.name}")
                st.download_button(
                    "Descargar programación actualizada",
                    data=st.session_state["reprog_excel"],
                    file_name=st.session_state["reprog_excel_nombre"],
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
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
print("OK: ¡Diseño de tarjetas en cascada aplicado! Ahora las horas se validan en tiempo real.")
