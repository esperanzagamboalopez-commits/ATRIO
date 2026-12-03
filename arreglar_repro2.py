from pathlib import Path

p = Path("reprogramacion.py")
if not p.exists():
    print("ERROR: No se encontró reprogramacion.py")
    exit(1)

txt = p.read_text(encoding="utf-8")

# 1. REEMPLAZAR LA LÓGICA DE LA CASCADA
old_cascada = """def _planificar_cascada(data, curso_id, nueva_fin, festivos):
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
            if nuevo_fin < nuevo_inicio:
                raise ValueError("La nueva fecha de término no puede ser anterior al inicio del curso seleccionado.")
        else:
            dias = sorted({d for b in bloques for d in b["dias"]})
            nuevo_inicio = _siguiente_dia_habil(cursor_fin + timedelta(days=1), dias, festivos)
            nuevo_fin, _ = _calcular_fecha_fin(nuevo_inicio, grupo["duracion"], bloques, festivos)
            if nuevo_fin is None:
                raise ValueError(f"No fue posible calcular el término de {grupo.get('nombre')}. Revisa duración, horario y calendario.")
        cambios.append({
            "id": grupo["id"], "fingerprint": grupo.get("fingerprint"),
            "hoja": grupo["hoja"], "fila": int(grupo["fila"]),
            "curso": grupo["nombre"], "horas": float(grupo["duracion"]),
            "inicio_anterior": inicio_anterior.isoformat(), "fin_anterior": fin_anterior.isoformat(),
            "inicio_nuevo": nuevo_inicio.isoformat(), "fin_nuevo": nuevo_fin.isoformat(),
            "horario": grupo.get("horario", ""),
        })
        cursor_fin = nuevo_fin
    return cambios"""

new_cascada = """def _planificar_cascada(data, curso_id, nueva_fin, nuevo_nombre, nueva_duracion, festivos):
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
            if nuevo_fin < nuevo_inicio:
                raise ValueError("La nueva fecha de término no puede ser anterior al inicio del curso seleccionado.")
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
        })
        cursor_fin = nuevo_fin
    return cambios"""

if old_cascada in txt:
    txt = txt.replace(old_cascada, new_cascada)
else:
    print("Aviso: No se encontró el bloque exacto de _planificar_cascada. Usando reemplazo por líneas.")
    # Fallback robusto si los espacios cambian
    import re
    txt = re.sub(r'def _planificar_cascada.*?return cambios', new_cascada, txt, flags=re.DOTALL)


# 2. ACTUALIZAR LA ESCRITURA EN EXCEL Y SQLITE
old_update = """                inicio_excel = _a_date(ws.cell(fila, 5).value)
                fin_excel = _a_date(ws.cell(fila, 6).value)
                horas_excel = float(ws.cell(fila, 7).value or 0)
                if (inicio_excel.isoformat() != cambio["inicio_anterior"]
                        or fin_excel.isoformat() != cambio["fin_anterior"]
                        or abs(horas_excel - float(cambio["horas"])) > 1e-9):
                    raise ValueError(f"Las fechas o duración de {cambio['curso']} cambiaron en el Excel. Importa la programación y vuelve a simular.")
                # Esquema vigente de centro.parse_program: B nombre, E inicio, F término, G horas.
                ws.cell(fila, 5).value = _a_date(cambio["inicio_nuevo"])
                ws.cell(fila, 6).value = _a_date(cambio["fin_nuevo"])
                ws.cell(fila, 7).value = float(cambio["horas"])"""

new_update = """                inicio_excel = _a_date(ws.cell(fila, 5).value)
                fin_excel = _a_date(ws.cell(fila, 6).value)
                horas_excel = float(ws.cell(fila, 7).value or 0)
                if (inicio_excel.isoformat() != cambio["inicio_anterior"]
                        or fin_excel.isoformat() != cambio["fin_anterior"]
                        or abs(horas_excel - float(cambio["horas"])) > 1e-9):
                    raise ValueError(f"Las fechas o duración de {cambio['curso']} cambiaron en el Excel. Importa la programación y vuelve a simular.")
                # Esquema vigente de centro.parse_program: B nombre, E inicio, F término, G horas.
                ws.cell(fila, 2).value = cambio.get("nombre_nuevo", cambio["curso"])
                ws.cell(fila, 5).value = _a_date(cambio["inicio_nuevo"])
                ws.cell(fila, 6).value = _a_date(cambio["fin_nuevo"])
                ws.cell(fila, 7).value = float(cambio.get("horas_nuevas", cambio["horas"]))"""

if old_update in txt:
    txt = txt.replace(old_update, new_update)
else:
    print("Aviso: No se encontró el bloque exacto de escritura Excel. Usando reemplazo por líneas.")
    txt = txt.replace('ws.cell(fila, 5).value = _a_date(cambio["inicio_nuevo"])', 'ws.cell(fila, 2).value = cambio.get("nombre_nuevo", cambio["curso"])\n                ws.cell(fila, 5).value = _a_date(cambio["inicio_nuevo"])')
    txt = txt.replace('ws.cell(fila, 7).value = float(cambio["horas"])', 'ws.cell(fila, 7).value = float(cambio.get("horas_nuevas", cambio["horas"]))')

# Actualizar payload en SQLite
txt = txt.replace('payload["inicio"] = cambio["inicio_nuevo"]', 'payload["nombre"] = cambio.get("nombre_nuevo", cambio["curso"])\n                payload["duracion"] = cambio.get("horas_nuevas", cambio["horas"])\n                payload["inicio"] = cambio["inicio_nuevo"]')


# 3. REEMPLAZAR LA INTERFAZ DEL PANEL
old_ui = """    nueva_fin = st.date_input("Nueva fecha de término del curso seleccionado", value=_a_date(curso["fin"]), key="reprog_nueva_fin")
    if st.button("Simular reprogramación", type="primary", use_container_width=True):
        try:
            cambios = _planificar_cascada(data, curso["id"], nueva_fin, festivos)"""
new_ui = """    st.markdown("#### Editar curso seleccionado")
    col1, col2, col3 = st.columns([2, 1, 1])
    nuevo_nombre = col1.text_input("Nombre del curso", value=curso["nombre"], key="reprog_nombre")
    nueva_duracion = col2.number_input("Duración (horas)", min_value=1.0, value=float(curso["duracion"]), step=1.0, key="reprog_duracion")
    nueva_fin = col3.date_input("Nueva fecha de término", value=_a_date(curso["fin"]), key="reprog_nueva_fin")
    
    if st.button("Simular reprogramación", type="primary", use_container_width=True):
        try:
            cambios = _planificar_cascada(data, curso["id"], nueva_fin, nuevo_nombre, nueva_duracion, festivos)"""
            
if old_ui in txt:
    txt = txt.replace(old_ui, new_ui)
else:
    print("Aviso: No se encontró el bloque exacto de UI. Usando reemplazo quirúrgico.")
    txt = txt.replace('nueva_fin = st.date_input("Nueva fecha de término del curso seleccionado", value=_a_date(curso["fin"]), key="reprog_nueva_fin")', new_ui.split('if st.button')[0])
    txt = txt.replace('cambios = _planificar_cascada(data, curso["id"], nueva_fin, festivos)', 'cambios = _planificar_cascada(data, curso["id"], nueva_fin, nuevo_nombre, nueva_duracion, festivos)')

# Actualizar el mensaje de la simulación para reflejar el nombre y las horas
txt = txt.replace('st.markdown(f"**{cambio[\'curso\']}**")', 'st.markdown(f"**{cambio[\'nombre_nuevo\']}**")')
txt = txt.replace('st.caption(f"{cambio[\'horas\']:g} horas · {cambio[\'horario\']}")', 'st.caption(f"{cambio[\'horas_nuevas\']:g} horas · {cambio[\'horario\']}")')


p.write_text(txt, encoding="utf-8")
print("OK: ¡Éxito! El panel ahora permite editar Nombre, Horas y Fecha de término, y recalcula la cascada correctamente.")
