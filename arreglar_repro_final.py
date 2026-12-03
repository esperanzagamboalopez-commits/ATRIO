from pathlib import Path
import re

p = Path("reprogramacion.py")
if not p.exists():
    print("ERROR: No se encontró reprogramacion.py")
    exit(1)

txt = p.read_text(encoding="utf-8")

# ==========================================
# 1. REEMPLAZAR LA FUNCIÓN DE CASCADA
# ==========================================
nueva_cascada = """def _planificar_cascada(data, curso_id, nueva_fin, nuevo_nombre, nueva_duracion, festivos):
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
            nombre_curso = nuevo_nombre.strip() if nuevo_nombre.strip() else grupo["nombre"]
            horas_curso = float(nueva_duracion)
        else:
            dias = sorted({d for b in bloques for d in b["dias"]})
            nuevo_inicio = _siguiente_dia_habil(cursor_fin + timedelta(days=1), dias, festivos)
            nombre_curso = grupo["nombre"]
            horas_curso = float(grupo["duracion"])
            nuevo_fin, _ = _calcular_fecha_fin(nuevo_inicio, horas_curso, bloques, festivos)
            if nuevo_fin is None:
                raise ValueError(f"No fue posible calcular el término de {grupo.get('nombre')}. Revisa duración, horario y calendario.")
        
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
    return cambios"""

txt = re.sub(r'def _planificar_cascada.*?return cambios', nueva_cascada, txt, flags=re.DOTALL)


# ==========================================
# 2. REEMPLAZAR EL PANEL VISUAL (UI)
# ==========================================
nueva_ui = """    st.markdown("#### Editar curso seleccionado")
    col1, col2, col3 = st.columns([2, 1, 1])
    nuevo_nombre = col1.text_input("Nombre del curso", value=curso["nombre"], key="reprog_nombre")
    nueva_duracion = col2.number_input("Duración (horas)", min_value=1.0, value=float(curso["duracion"]), step=1.0, key="reprog_duracion")
    nueva_fin = col3.date_input("Nueva fecha de término", value=_a_date(curso["fin"]), key="reprog_nueva_fin")
    
    # Validaciones del documento
    bloques_sel = _extraer_horario(curso.get("horario", ""))
    horas_por_dia = sum(b["duracion"] for b in bloques_sel) if bloques_sel else 0
    if horas_por_dia > 0 and nueva_duracion % horas_por_dia != 0:
        st.warning(f"⚠️ **Incompatibilidad de horas:** Solicitaste {nueva_duracion:g} horas. El horario permite bloques de {horas_por_dia:g} horas por día. La duración debería ser múltiplo de {horas_por_dia:g}.")
    
    if nuevo_nombre.strip() and nuevo_nombre.strip() != curso["nombre"]:
        st.info("ℹ️ **Cambio de nombre:** Al modificar el nombre del curso, se requerirá elaborar un **PEA nuevo**. El documento anterior se conservará como histórico.")

    if st.button("Simular reprogramación", type="primary", use_container_width=True):
        try:
            cambios = _planificar_cascada(data, curso["id"], nueva_fin, nuevo_nombre, nueva_duracion, festivos)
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
        )"""

# Reemplazar desde "st.markdown('#### Editar curso seleccionado')" hasta el final de la función
idx = txt.find('    st.markdown("#### Editar curso seleccionado")')
if idx != -1:
    txt = txt[:idx] + nueva_ui
else:
    # Fallback por si el markdown cambió
    idx2 = txt.find('    nueva_fin = st.date_input')
    if idx2 != -1:
        txt = txt[:idx2] + nueva_ui

p.write_text(txt, encoding="utf-8")
print("OK: ¡Módulo reescrito según las reglas del documento! Todo listo.")
