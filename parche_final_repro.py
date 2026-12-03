from pathlib import Path
import re

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

# 1. ACTUALIZAR LA LÓGICA DE CASCADA (Permitir editar subsecuentes)
nueva_cascada = """def _planificar_cascada(data, curso_id, nueva_fin, subsecuentes_mods, festivos):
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
            raise ValueError(f"No se pudo interpretar el horario de {grupo.get('nombre', 'un curso')}; no se aplicó ningún cambio.")
        inicio_anterior, fin_anterior = _a_date(grupo["inicio"]), _a_date(grupo["fin"])
        
        if posicion == 0:
            nuevo_inicio = inicio_anterior
            nuevo_fin = nueva_fin
            nombre_curso = grupo["nombre"]
            horas_curso = float(grupo["duracion"])
            if nuevo_fin < nuevo_inicio:
                raise ValueError("La nueva fecha de término no puede ser anterior al inicio del curso seleccionado.")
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

"""

# 2. ACTUALIZAR EL GUARDADO (Parche para Windows)
nuevo_guardado = """def _actualizar_excel_y_db_impl(cambios, excel_path=None):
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

        fd, temp_path = tempfile.mkstemp(suffix=".xlsx", dir=str(excel.parent))
        os.close(fd)
        wb.save(temp_path)
        wb.close()
        
        shutil.copyfile(temp_path, excel)
        os.unlink(temp_path)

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
        with open(excel, 'rb') as f:
            if not f.read(2) == b'PK':
                raise ValueError("El archivo Excel se corrompió al guardar.")
        return backup, excel
    except Exception as e:
        try:
            wb.close()
        except Exception:
            pass
        raise e

"""

# 3. ACTUALIZAR LA INTERFAZ (UI)
nueva_ui = """def render_reprogramacion(data, today):
    st.markdown(\"\"\"
    <div class="hero-pendientes" style="background:linear-gradient(109deg,rgba(255,20,147,.12),var(--atrio-surface) 55%,rgba(212,175,55,.16));border-radius:14px;padding:24px 26px;color:var(--atrio-titulo);border:1px solid rgba(212,175,55,.35);box-shadow:var(--atrio-sombra);margin-bottom:20px">
      <div style="font-size:10px;font-weight:800;letter-spacing:1.5px;color:#D4AF37;margin-bottom:8px">JEFATURA DE CAPACITACIÓN</div>
      <h1 style="margin:0;font-family:Georgia,serif;font-size:32px">Reprogramación</h1>
      <p style="margin:5px 0 0;font-family:Georgia,serif;color:var(--atrio-tinta)">Simulación y aplicación de cascada por docente y carril horario</p>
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

    docentes = sorted({g["hoja"] for g in operativos})
    docente = st.selectbox("Docente", docentes, key="reprog_docente")
    cursos = sorted([g for g in operativos if g["hoja"] == docente], key=lambda g: (_a_date(g["inicio"]), g.get("fila", 0)))
    curso = st.selectbox(
        "Curso desde el que inicia la cascada", cursos,
        format_func=lambda g: f"{g['nombre']} · {_fmt_fecha(g['inicio'])} a {_fmt_fecha(g['fin'])} · {g['horario']}",
        key="reprog_curso",
    )

    clave = _clave_carril(curso.get("horario", ""))
    carril = [g for g in operativos if g.get("hoja") == curso.get("hoja") and _clave_carril(g.get("horario", "")) == clave]
    carril.sort(key=lambda g: (_a_date(g["inicio"]), int(g.get("fila") or 0)))
    indice = next(i for i, g in enumerate(carril) if g["id"] == curso["id"])
    afectados = carril[indice:]

    st.markdown("#### 1. Curso seleccionado")
    st.caption("Modifica únicamente la fecha de término. El nombre y horas se conservan.")
    nueva_fin = st.date_input("Nueva fecha de término", value=_a_date(curso["fin"]), key="reprog_nueva_fin")
    
    if nueva_fin.weekday() == 6:
        st.warning("⚠️ La fecha elegida cae en domingo. El siguiente curso iniciará el día hábil posterior.")
    if nueva_fin in festivos:
        st.warning("⚠️ La fecha elegida cae en un día festivo. El siguiente curso iniciará el día hábil posterior.")

    subsecuentes_mods = {}
    if len(afectados) > 1:
        st.markdown("#### 2. Cursos subsecuentes en el carril")
        st.caption("Puedes ajustar el nombre y la duración de los siguientes cursos. El sistema recalculará sus fechas.")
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

    if cambios:
        st.markdown("### Resultado de la simulación")
        st.caption(f"{len(cambios)} curso(s) incluidos en la cascada. Revisa los cambios antes de aplicar.")
        
        import pandas as pd
        df_data = []
        for c in cambios:
            df_data.append({
                "Curso": c["nombre_nuevo"],
                "Horas": c["horas_nuevas"],
                "Inicio Anterior": _fmt_fecha(c["inicio_anterior"]),
                "Nuevo Inicio": _fmt_fecha(c["inicio_nuevo"]),
                "Término Anterior": _fmt_fecha(c["fin_anterior"]),
                "Nuevo Término": _fmt_fecha(c["fin_nuevo"]),
                "PEA Nuevo": "SÍ (Cambio nombre)" if c.get("requiere_pea") else "No"
            })
        st.dataframe(df_data, hide_index=True, use_container_width=True)
        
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

# --- EJECUTAR REEMPLAZOS ---
# Reemplazar la cascada
pattern_cascada = re.compile(r'def _planificar_cascada\(data, curso_id, nueva_fin, festivos\):.*?return cambios', re.DOTALL)
txt = pattern_cascada.sub(nueva_cascada, txt)

# Reemplazar el guardado
pattern_guardado = re.compile(r'def _actualizar_excel_y_db_impl\(cambios, excel_path=None\):.*?temp\.unlink\(missing_ok=True\)', re.DOTALL)
txt = pattern_guardado.sub(nuevo_guardado, txt)

# Reemplazar la UI
pattern_ui = re.compile(r'def render_reprogramacion\(data, today\):.*?(?=\Z|\ndef )', re.DOTALL)
txt = pattern_ui.sub(nueva_ui + '\n', txt)

p.write_text(txt, encoding="utf-8")
print("OK: ¡Código restaurado con TODAS las mejoras (subsecuentes + guardado Windows)!")
