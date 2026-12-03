from pathlib import Path

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

# 1. Modificar la lógica de la cascada para que calcule el fin del primer curso
old_logic = """        if posicion == 0:
            nuevo_inicio = inicio_anterior
            nuevo_fin = nueva_fin
            if nuevo_fin < nuevo_inicio:
                raise ValueError("La nueva fecha de término no puede ser anterior al inicio del curso seleccionado.")
            nombre_curso = nuevo_nombre.strip() if nuevo_nombre.strip() else grupo["nombre"]
            horas_curso = float(nueva_duracion)"""

new_logic = """        if posicion == 0:
            nuevo_inicio = inicio_anterior
            nombre_curso = nuevo_nombre.strip() if nuevo_nombre.strip() else grupo["nombre"]
            horas_curso = float(nueva_duracion)
            nuevo_fin, _ = _calcular_fecha_fin(nuevo_inicio, horas_curso, bloques, festivos)
            if nuevo_fin is None:
                raise ValueError(f"No fue posible calcular el término de {grupo.get('nombre')}.")"""

txt = txt.replace(old_logic, new_logic)

# 2. Cambiar la firma de la función
txt = txt.replace('def _planificar_cascada(data, curso_id, nueva_fin, nuevo_nombre, nueva_duracion, festivos):', 'def _planificar_cascada(data, curso_id, nuevo_nombre, nueva_duracion, festivos):')

# 3. Actualizar la interfaz para quitar el campo de fecha
old_ui = """    st.markdown("#### Editar curso seleccionado")
    col1, col2, col3 = st.columns([2, 1, 1])
    nuevo_nombre = col1.text_input("Nombre del curso", value=curso["nombre"], key="reprog_nombre")
    nueva_duracion = col2.number_input("Duración (horas)", min_value=1.0, value=float(curso["duracion"]), step=1.0, key="reprog_duracion")
    nueva_fin = col3.date_input("Nueva fecha de término", value=_a_date(curso["fin"]), key="reprog_nueva_fin")
    
    if st.button("Simular reprogramación", type="primary", use_container_width=True):
        try:
            cambios = _planificar_cascada(data, curso["id"], nueva_fin, nuevo_nombre, nueva_duracion, festivos)"""

new_ui = """    st.markdown("#### Editar curso seleccionado")
    col1, col2 = st.columns([2, 1])
    nuevo_nombre = col1.text_input("Nombre del curso", value=curso["nombre"], key="reprog_nombre")
    nueva_duracion = col2.number_input("Duración (horas)", min_value=1.0, value=float(curso["duracion"]), step=1.0, key="reprog_duracion")
    
    if st.button("Simular reprogramación", type="primary", use_container_width=True):
        try:
            cambios = _planificar_cascada(data, curso["id"], nuevo_nombre, nueva_duracion, festivos)"""

txt = txt.replace(old_ui, new_ui)

# 4. Quitar la validación que comparaba la fecha
txt = txt.replace('or cambios[0]["inicio_nuevo"] != nueva_inicio.isoformat()', '')
txt = txt.replace('or cambios[0]["fin_nuevo"] != nueva_fin.isoformat()', '')

p.write_text(txt, encoding="utf-8")
print("OK: ¡Cálculo automático de fechas aplicado! El sistema ya no pedirá fecha manual.")
