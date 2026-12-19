"""Hoja de inicio operativa y cargador compartido del Centro de Pendientes."""
import calendar
from collections import Counter, defaultdict
from datetime import date
import io
import re
import struct
import unicodedata
import zipfile

import streamlit as st
import centro as C
import calendario as CAL
import cortes
from motor_pendientes import construir_pendientes


def cargar_tareas(grupos, hoy):
    estados = {str(g["id"]): C.status(g["id"]) for g in grupos}
    school = C.setting("hojas03_school", {}) or {}
    credenciales = C.setting("hojas03_credentials", {}) or {}
    festivos = []
    ruta_festivos = C.ruta_dias_sin_clase()
    if ruta_festivos and ruta_festivos.is_file():
        try:
            import json
            festivos = json.loads(ruta_festivos.read_text(encoding="utf-8"))
        except Exception:
            pass

    alumnos = {}
    periodos = {}
    try:
        import hojas
        _, _, _, v, e, _ = hojas.snapshot(grupos)
        alumnos = {str(k): len(v) for k, v in e.items()}
        periodos = {str(k): v.get("periodo") for k, v in v.items()}
    except Exception:
        pass

    eventos = []
    try:
        eventos = CAL.obtener_pendientes(limite=1500)
    except Exception:
        pass

    return construir_pendientes(
        grupos, hoy, estados=estados, estados_control_escolar=school,
        estados_credenciales=credenciales, eventos_calendario=eventos,
        dias_inhabiles=festivos, alumnos_por_grupo=alumnos, periodos_sisae=periodos
    )

VERSION_INICIO = "Inicio SISAE · V8"
_MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio',
          'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre')
_SIN_PERIODO = 'Periodo pendiente de verificar'
_SIN_ESP = 'Nombre de especialidad pendiente de verificar'


def _texto(valor, pendiente=''):
    texto = str(valor or '').strip()
    # Solo revertir un error UTF-8/Windows-1252 cuando la conversión es íntegra.
    for _ in range(2):
        if not any(x in texto for x in ('Ã', 'Â', 'â€', 'ðŸ')):
            break
        try:
            texto = texto.encode('cp1252').decode('utf-8')
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
    if not texto or any(x in texto for x in ('�', '\x00', 'Ã', 'Â', 'â€', 'ðŸ')):
        return pendiente
    return unicodedata.normalize('NFC', texto)


def _clave(valor):
    texto = str(valor or '').strip().upper()
    return texto.split('.', 1)[0] if re.fullmatch(r'\d+\.0+', texto) else texto


def _identidades(inscripciones):
    """Cruce local; solo salen claves opacas (en memoria) y un conteo de incidencias."""
    curp_por_control = defaultdict(set)
    datos = []
    for fila in inscripciones:
        control = _clave(fila['ID_ALUMNO'])
        curp = ''.join(fila['CURP'].split()).upper()
        curp = curp if re.fullmatch(r'[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d', curp) else ''
        if control and curp:
            curp_por_control[control].add(curp)
        nombre = ' '.join(_texto(fila[c]) for c in ('NOMBRE', 'A_PATERNO', 'A_MATERNO'))
        nombre = unicodedata.normalize('NFKD', nombre.casefold())
        nombre = ' '.join(''.join(c for c in nombre if not unicodedata.combining(c)).split())
        if not _texto(fila['NOMBRE']):
            nombre = ''
        datos.append((control, curp, nombre))
    claves = []
    nombres = defaultdict(set)
    claves_por_nombre = defaultdict(set)
    for control, curp, nombre in datos:
        opciones = curp_por_control[control]
        if len(opciones) > 1 or not nombre or not (control or curp):
            claves.append(None)
            continue
        curp = curp or next(iter(opciones), '')
        clave = ('CURP', curp) if curp else ('CONTROL', control)
        claves.append(clave)
        nombres[clave].add(nombre)
        claves_por_nombre[nombre].add(clave)
    en_revision = {k for k, ns in nombres.items() if len(ns) > 1}
    # No fusionar por nombre; si hay controles sin CURP, un homónimo o un control
    # alternativo no se pueden distinguir con certeza en este corte.
    for identificadores in claves_por_nombre.values():
        if len(identificadores) > 1 and any(k[0] == 'CONTROL' for k in identificadores):
            en_revision.update(identificadores)
    return [None if k in en_revision else k for k in claves]


def _cargar_corte(ruta):
    raw = ruta.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as zip_sisae:
        archivos = defaultdict(list)
        for ruta_dbf in zip_sisae.namelist():
            nombre = ruta_dbf.strip().replace('\\', '/').rsplit('/', 1)[-1].upper()
            archivos[nombre].append(ruta_dbf)
        if any(len(archivos[n]) != 1 for n in (cortes.G, cortes.I, 'ESP.DBF')):
            raise ValueError('Faltan tablas o están repetidas')
        tablas = cortes.validate(raw)
        catalogo = C.dbf(zip_sisae.read(archivos['ESP.DBF'][0]))
    especialidades = defaultdict(set)
    for fila in catalogo:
        llave = (_clave(fila['CLV_AREA']), _clave(fila['CLV_ESP']))
        nombre = _texto(fila['NOM_ESP'])
        if all(llave) and nombre:
            especialidades[llave].add(nombre)

    grupos = {}
    for fila in tablas[cortes.G]:
        clave = _clave(fila['CLAVE_CURS'])
        if not clave or clave in grupos:
            raise ValueError('Clave de grupo ambigua')
        esp = (_clave(fila['CLV_AREA']), _clave(fila['CLV_ESP']))
        nombres = especialidades[esp]
        grupos[clave] = {
            'clave': clave, 'curso': _texto(fila['NOM_CURSO'], 'Nombre de curso pendiente'),
            'periodo': _texto(fila['PERIODO'], _SIN_PERIODO),
            'esp': esp, 'especialidad': next(iter(nombres)) if len(nombres) == 1 else _SIN_ESP,
            'identidades': [],
        }
    inscripciones = tablas[cortes.I]
    fuera = sum(_clave(fila['CLV_CURSO']) not in grupos for fila in inscripciones)
    if fuera:
        return [], C.sha(raw), fuera
    for fila, identidad in zip(inscripciones, _identidades(inscripciones)):
        grupos[_clave(fila['CLV_CURSO'])]['identidades'].append(identidad)
    return list(grupos.values()), C.sha(raw), 0


def _conteos(grupos):
    claves = set()
    inscripciones = 0
    con_alumnos = 0
    por_revisar = 0
    for g in grupos:
        filas = g['identidades']
        con_alumnos += bool(filas)
        inscripciones += len(filas)
        por_revisar += filas.count(None)
        claves.update(k for k in filas if k is not None)
    return {
        'Grupos': len(grupos), 'Con alumnos': con_alumnos,
        'Sin alumnos': len(grupos) - con_alumnos, 'Inscripciones': inscripciones,
        'Alumnos únicos': len(claves) if not por_revisar else 'Pendiente',
    }, por_revisar


def _desglose(grupos, campo, etiqueta, rotulo=str):
    particiones = defaultdict(list)
    for g in grupos:
        particiones[g[campo]].append(g)
    return [{etiqueta: rotulo(k), **_conteos(particiones[k])[0]}
            for k in sorted(particiones, key=rotulo)]


def _periodo(valor):
    return _SIN_PERIODO if valor == _SIN_PERIODO else 'Periodo ' + valor


def _render_sisae():
    st.header('Panorama SISAE')
    ruta = C.RES / 'SISAE.zip'
    if not ruta.is_file():
        st.info('No hay corte SISAE activo. Importa el ZIP en SISAE · Cortes y selecciona «Usar como corte actual».')
        return
    try:
        grupos, digest, fuera = _cargar_corte(ruta)
    except (OSError, KeyError, ValueError, IndexError, RuntimeError, struct.error, zipfile.BadZipFile):
        st.warning('No se pudo validar el ZIP activo. Revisa el respaldo completo en SISAE · Cortes. No se muestran cifras.')
        return
    meta = C.setting('corte_' + digest, {})
    fecha = (meta.get('date') if isinstance(meta, dict) else '') or cortes.KNOWN.get(digest, '')
    try:
        fecha = date.fromisoformat(fecha).strftime('%d/%m/%Y')
    except (TypeError, ValueError):
        fecha = 'fecha de corte pendiente de verificar'
    st.caption(f'Fuente: ZIP activo SISAE.zip · {fecha} · Huella {digest[:12]}')
    st.caption('Periodo de inicio: el campo del grupo en PROG_CURSOS1.DBF. '
               'No es el periodo de egreso. Se incluyen todos los grupos del ZIP, sin excluir CERESO; '
               'no se comprueba su cobertura fuera de este archivo.')
    if fuera:
        st.warning(f'{fuera} inscripciones no coinciden con un grupo del corte. No se muestran totales hasta revisar el cruce.')
        return

    nombres = {g['esp']: g['especialidad'] for g in grupos}
    repetidos = Counter(nombres.values())

    def rotulo_esp(clave):
        nombre = nombres[clave]
        if nombre == _SIN_ESP or repetidos[nombre] > 1:
            return f'{nombre} · {"-".join(clave).strip("-") or "sin clave"}'
        return nombre

    izquierda, derecha = st.columns(2)
    periodo = izquierda.selectbox('Periodo de inicio', [None, *sorted({g['periodo'] for g in grupos})],
                                 format_func=lambda v: 'Todos los periodos' if v is None else _periodo(v),
                                 key='inicio_v8_periodo_' + digest[:12])
    esp = derecha.selectbox('Especialidad', [None, *sorted(nombres, key=rotulo_esp)],
                            format_func=lambda v: 'Todas las especialidades' if v is None else rotulo_esp(v),
                            key='inicio_v8_esp_' + digest[:12])
    seleccion = [g for g in grupos if (periodo is None or periodo == g['periodo'])
                and (esp is None or esp == g['esp'])]
    conteos, ambiguas = _conteos(seleccion)
    for columna, (label, valor) in zip(st.columns(5), conteos.items()):
        columna.metric('Cursos dados de alta' if label == 'Grupos' else label, valor)
    st.caption('Inscripciones: filas no borradas del ZIP enlazadas por grupo. Alumnos únicos: '
               'CURP con respaldo por número de control y revisión local de nombres. '
               'Los alumnos únicos pueden repetirse entre renglones del desglose; no se suman.')
    if ambiguas:
        st.warning(f'Conteo de alumnos únicos pendiente: {ambiguas} inscripciones requieren verificar identidad. No se muestran nombres ni números de control.')
    if not seleccion:
        st.caption('No hay grupos para esta selección.')
        return
    for titulo, campo, etiqueta, rotulo in (
        ('Por periodo de inicio', 'periodo', 'Periodo', _periodo),
        ('Por especialidad', 'esp', 'Especialidad', rotulo_esp),
    ):
        with st.expander(titulo, expanded=True):
            filas = _desglose(seleccion, campo, etiqueta, rotulo)
            st.dataframe([{**fila, 'Alumnos únicos': str(fila['Alumnos únicos'])} for fila in filas],
                         hide_index=True)
    with st.expander('Detalle de grupos del corte'):
        st.dataframe([{'Grupo': g['clave'], 'Curso': g['curso'], 'Periodo de inicio': _periodo(g['periodo']),
                       'Especialidad': rotulo_esp(g['esp']), 'Inscripciones': len(g['identidades'])}
                      for g in seleccion], hide_index=True)


def _render_programacion(grupos, hoy):
    st.header('Panorama de capacitación')
    st.caption('Fuente: programación activa de ATRIO. Terminados por fecha de término anterior a hoy, no por constancias. '
               'Los filtros de SISAE no cambian estos conteos.')
    estados = ('Terminados', 'En curso', 'Por iniciar', 'Fechas por verificar')
    tipos = ('Extensión', 'Regulares', 'Repositorio', 'Tipo por verificar')
    detalle = defaultdict(list)
    for g in grupos:
        tipo = {'extensión': 'Extensión', 'extension': 'Extensión', 'regular': 'Regulares',
                'repositorio': 'Repositorio'}.get(str(g.get('tipo', '')).strip().casefold(), tipos[-1])
        try:
            inicio, fin = (date.fromisoformat(str(g[k])[:10]) for k in ('inicio', 'fin'))
            estado = estados[3] if inicio > fin else estados[0] if fin < hoy else estados[2] if inicio > hoy else estados[1]
            fechas = {'Inicio': inicio.strftime('%d/%m/%Y'), 'Término': fin.strftime('%d/%m/%Y')}
        except (ValueError, KeyError):
            estado = estados[3]
            fechas = {'Inicio': 'Por verificar', 'Término': 'Por verificar'}
        detalle[tipo].append({'Curso': _texto(g.get('nombre'), 'Nombre pendiente'), **fechas,
                              'Horario': _texto(g.get('horario'), 'Por verificar'), 'Estado': estado})
    conteos = Counter(fila['Estado'] for filas in detalle.values() for fila in filas)
    for col, (titulo, n) in zip(st.columns(3), (
        ('Programados', len(grupos)), ('Terminados', conteos[estados[0]]),
        ('Faltan por terminar', conteos[estados[1]] + conteos[estados[2]]),
    )):
        col.metric(titulo, n)
    if conteos[estados[3]]:
        st.caption(f'{conteos[estados[3]]} grupos tienen fechas por verificar y no se clasifican por avance.')
    for tipo in tipos:
        if tipo == tipos[-1] and not detalle[tipo]:
            continue
        filas = detalle[tipo]
        por_estado = Counter(f['Estado'] for f in filas)
        with st.expander(f'{tipo} · {len(filas)} grupos'):
            if filas:
                st.caption(f'{por_estado[estados[0]]} terminados · {por_estado[estados[1]]} en curso · '
                           f'{por_estado[estados[2]]} por iniciar')
                st.dataframe(filas, hide_index=True)
            else:
                st.caption('Sin grupos programados de este tipo.')


def render(grupos, hoy, **kwargs):
    hoy = hoy if isinstance(hoy, date) else date.fromisoformat(str(hoy)[:10])
    dias = calendar.monthrange(hoy.year, hoy.month)[1]
    st.caption(VERSION_INICIO)
    st.caption(f'Hoy: {hoy.day} de {_MESES[hoy.month - 1]} de {hoy.year} · Día {hoy.day} de {dias} · Faltan {dias - hoy.day} días para terminar el mes.')
    _render_sisae()
    st.divider()
    _render_programacion(grupos, hoy)
