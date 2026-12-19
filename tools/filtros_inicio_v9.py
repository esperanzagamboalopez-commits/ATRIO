"""Filtros de Inicio; se usan dentro del renderizador para mantener un BAT de un archivo."""


def atributos_filtro(origen, es_sisae=False):
    campos = {str(k).upper().strip(): _texto(v) for k, v in origen.items()}
    docente = campos.get('DOC_NOM' if es_sisae else 'HOJA') or 'Docente por verificar'
    horario = campos.get('HORARIO', '')
    turnos_validos = {'M': 'Matutino', 'V': 'Vespertino', 'MATUTINO': 'Matutino', 'VESPERTINO': 'Vespertino'}
    turnos = {turnos_validos[v] for k in ('TURNO', 'CLV_TURNO', 'CVE_TURNO', 'TURNO_CUR', 'TURNO_CURS')
              if (v := campos.get(k, '').upper()) in turnos_validos}
    for marca in re.findall(r'\bTURNO\s*[:=\-]?\s*(MATUTINO|VESPERTINO|M|V)\b', horario.upper()):
        turnos.add(turnos_validos[marca])
    turno = next(iter(turnos)) if len(turnos) == 1 else 'Turno por verificar'
    nombres = ('NOM_CURSO', 'SEDE', 'AULA', 'LUGAR', 'POBLACION', 'MODALIDAD', 'TIPO', 'TIPO_CURSO',
               'TIPO_CUR', 'TIP_CURSO', 'NOM_SEDE', 'NOM_LUGAR', 'INSTITUC', 'ACM', 'CERESO') if es_sisae else (
               'NOMBRE', 'AULA', 'POBLACION', 'OBSERVACIONES', 'SEDE', 'MODALIDAD')
    lugares = [campos.get(k, '').upper() for k in nombres]
    marca_acm = any(re.search(r'\b(?:ACM|CERESO)\b', lugar) and
                    not re.search(r'\b(?:SIN|NO)\s+(?:ACM|CERESO)\b', lugar) for lugar in lugares)
    if any(campos.get(k, '').upper() in ('S', 'SI', 'SÍ', '1', 'T', 'TRUE') for k in ('ACM', 'CERESO')):
        marca_acm = True
    clase = 'CERESO (ACM)' if marca_acm else 'Sin marca CERESO/ACM'
    return {'docente': docente, 'turno': turno, 'ambito': clase}


def filtros_docente_turno_cereso(filas, prefijo):
    columnas = st.columns(3)
    elegidos = {}
    for col, campo, titulo, todos in zip(columnas, ('docente', 'turno', 'ambito'),
            ('Docente', 'Turno', 'CERESO (ACM)'), ('Todos los docentes', 'Todos los turnos', 'Todos los grupos')):
        opciones = sorted({g[campo] for g in filas}, key=str.casefold)
        elegidos[campo] = col.selectbox(titulo, [None, *opciones],
            format_func=lambda valor, todos=todos: todos if valor is None else valor,
            key=prefijo + '_' + campo)
    st.caption('Turno según la marca M/V. Sin marca o si hay conflicto: por verificar. '
               'Sin marca CERESO/ACM no confirma que un grupo sea ajeno a CERESO.')
    return [g for g in filas if all(valor is None or g[campo] == valor for campo, valor in elegidos.items())]
