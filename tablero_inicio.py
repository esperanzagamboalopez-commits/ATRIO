# -*- coding: utf-8 -*-
"""Inicio SISAE premium V7 (V4 + marcador visible; instalador corregido): panorama completo, filtros y texto sin simbolos raros.
Solo conteos; no muestra nombres de alumnos ni datos personales.
"""
from collections import Counter
from datetime import date
import calendar as _cal
import unicodedata
import zipfile
import io
import struct

import streamlit as st

try:
    import centro as C
except Exception:
    C = None

SISAE_PREMIUM_V7 = "Inicio SISAE V7"

ESPECIALIDADES = {
    "04-17": "Artes Gráficas",
    "07-23": "Electricidad",
    "16-30": "Máquinas-Herramienta",
    "16-31": "Soldadura y Pailería",
    "18-41": "Refrigeración y Aire Acondicionado",
    "19-48": "Informática",
    "19-49": "Informática (Windows y Ofimática)",
    "20-51": "Inglés",
    "23-65": "Administración",
}


def cargar_tareas(grupos, hoy):
    """Compatibilidad con pendientes.py: misma logica del tablero original."""
    import json
    import calendario as CAL
    from motor_pendientes import construir_pendientes
    estados = {str(g["id"]): C.status(g["id"]) for g in grupos}
    school = C.setting("hojas03_school", {}) or {}
    credenciales = C.setting("hojas03_credentials", {}) or {}
    festivos = []
    ruta_festivos = C.ruta_dias_sin_clase()
    if ruta_festivos and ruta_festivos.is_file():
        try:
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

def _limpio(texto):
    """Repara texto mal codificado (mojibake) y quita simbolos problematicos."""
    s = str(texto or "")
    for _ in range(2):
        try:
            reparado = s.encode("cp1252").decode("utf-8")
        except Exception:
            break
        if reparado == s:
            break
        s = reparado
    reemplazos = {
        "\u00c2\u00b7": " - ", "\u00c2": "", "\u00e3\u20ac\u201d": " - ",
        "\u00e2\u20ac\u201d": " - ", "\u00e2\u20ac\u201c": " - ",
        "\u2192": "", "\u00b7": " - ",
    }
    for malo, bueno in reemplazos.items():
        s = s.replace(malo, bueno)
    return " ".join(s.split())


def _sin_acentos(texto):
    s = unicodedata.normalize("NFKD", _limpio(texto))
    return "".join(c for c in s if not unicodedata.combining(c)).casefold().strip()


def _dbf(datos):
    if len(datos) < 32:
        return []
    total = struct.unpack("<I", datos[4:8])[0]
    cabecera = struct.unpack("<H", datos[8:10])[0]
    largo = struct.unpack("<H", datos[10:12])[0]
    campos, pos = [], 1
    for i in range(32, cabecera - 1, 32):
        if datos[i] == 0x0D:
            break
        nombre = datos[i:i + 11].split(b"\0")[0].decode("ascii", "replace")
        campos.append((nombre, pos, datos[i + 16]))
        pos += datos[i + 16]
    filas = []
    for r in range(total):
        rec = datos[cabecera + r * largo: cabecera + (r + 1) * largo]
        if len(rec) < largo or rec[:1] == b"*":
            continue
        filas.append({
            nombre: rec[o:o + ln].decode("cp1252", "replace").strip()
            for nombre, o, ln in campos
        })
    return filas


def _corte():
    """Lee el corte SISAE activo; devuelve (cursos, inscripciones, fecha)."""
    crudo = None
    if C is not None:
        try:
            ruta = C.RES / "SISAE.zip"
            if ruta.is_file():
                crudo = ruta.read_bytes()
        except Exception:
            crudo = None
    if crudo is None:
        return [], [], "Sin corte cargado"
    try:
        if C is not None and hasattr(C, "sisae_bytes"):
            tablas = C.sisae_bytes(crudo)
            cursos = tablas["PROG_CURSOS1.DBF"]
            inscripciones = tablas["INSCRIPCION.DBF"]
            fecha = "Corte activo"
            try:
                fecha = str(C.setting("corte_" + C.sha(crudo), {}).get("date") or fecha)
            except Exception:
                pass
            return cursos, inscripciones, fecha
    except Exception:
        pass
    try:
        with zipfile.ZipFile(io.BytesIO(crudo)) as z:
            nombres = {n.upper().split("/")[-1]: n for n in z.namelist()}
            cursos = _dbf(z.read(nombres["PROG_CURSOS1.DBF"]))
            inscripciones = _dbf(z.read(nombres["INSCRIPCION.DBF"]))
        return cursos, inscripciones, "Corte activo"
    except Exception:
        return [], [], "No se pudo leer el corte"


def _especialidad(curso):
    codigo = "%s-%s" % (str(curso.get("CLV_AREA", "")).strip(),
                         str(curso.get("CLV_ESP", "")).strip())
    return ESPECIALIDADES.get(codigo, "Especialidad " + codigo)


def _fecha(valor):
    s = str(valor or "")[:10]
    try:
        return date.fromisoformat(s)
    except Exception:
        return None


def _calendario_simple(hoy):
    meses = ["enero","febrero","marzo","abril","mayo","junio","julio",
             "agosto","septiembre","octubre","noviembre","diciembre"]
    dias = ["lunes","martes","miércoles","jueves","viernes","sábado","domingo"]
    total = _cal.monthrange(hoy.year, hoy.month)[1]
    st.markdown("## %s %d de %s de %d" % (dias[hoy.weekday()].capitalize(),
                hoy.day, meses[hoy.month - 1], hoy.year))
    m = st.columns(3)
    m[0].metric("Día actual", hoy.day)
    m[1].metric("Días del mes", total)
    m[2].metric("Días que faltan del mes", total - hoy.day)
    semanas = _cal.monthcalendar(hoy.year, hoy.month)
    st.table([{"Lun": d[0] or "", "Mar": d[1] or "", "Mié": d[2] or "",
               "Jue": d[3] or "", "Vie": d[4] or "", "Sáb": d[5] or "",
               "Dom": d[6] or ""} for d in semanas])
    st.caption("Hoy es el día %d de %d del mes." % (hoy.day, total))


def render(grupos=None, hoy=None, **_kwargs):
    hoy = hoy if isinstance(hoy, date) else date.today()
    grupos = [g for g in (grupos or []) if isinstance(g, dict)]
    cursos, inscripciones, corte = _corte()
    por_curso = Counter(str(r.get("CLV_CURSO") or r.get("CLAVE_CURS") or "").strip()
                         for r in inscripciones)

    st.caption(SISAE_PREMIUM_V7)
    _calendario_simple(hoy)
    st.markdown("## SISAE")
    st.caption("Corte importado: " + _limpio(corte) +
               ". Solo conteos, sin datos personales.")
    if not cursos:
        st.info("Sin corte SISAE cargado. Importa el ZIP en SISAE - Cortes.")
    else:
        periodos = sorted({str(c.get("PERIODO", "")).strip() for c in cursos
                           if str(c.get("PERIODO", "")).strip()})
        especialidades = sorted({_especialidad(c) for c in cursos})
        f1, f2 = st.columns(2)
        periodo = f1.selectbox("Periodo de inicio", ["Todos"] + periodos,
                               key="inicio_sisae_periodo")
        especialidad = f2.selectbox("Especialidad", ["Todas"] + especialidades,
                                    key="inicio_sisae_especialidad")
        elegidos = [c for c in cursos
                    if (periodo == "Todos" or str(c.get("PERIODO", "")).strip() == periodo)
                    and (especialidad == "Todas" or _especialidad(c) == especialidad)]
        claves = {str(c.get("CLAVE_CURS", "")).strip() for c in elegidos}
        insc = [r for r in inscripciones
                if str(r.get("CLV_CURSO") or r.get("CLAVE_CURS") or "").strip() in claves]
        con_alumnos = sum(1 for c in elegidos
                          if por_curso.get(str(c.get("CLAVE_CURS", "")).strip(), 0) > 0)
        m = st.columns(5)
        m[0].metric("Cursos dados de alta", len(elegidos))
        m[1].metric("Grupos con alumnos", con_alumnos)
        m[2].metric("Grupos sin alumnos", len(elegidos) - con_alumnos)
        m[3].metric("Alumnos inscritos", len(insc))
        m[4].metric("Alumnos únicos",
                    len({str(r.get("ID_ALUMNO", "")).strip() for r in insc
                         if str(r.get("ID_ALUMNO", "")).strip()}))

        izq, der = st.columns(2)
        with izq:
            st.markdown("### Por periodo de inicio")
            for per, n in sorted(Counter(str(c.get("PERIODO", "")).strip()
                                         for c in elegidos).items()):
                st.write("Periodo %s: **%d grupos**" % (per, n))
        with der:
            st.markdown("### Por especialidad")
            for esp, n in Counter(_especialidad(c) for c in elegidos).most_common():
                st.write("%s: **%d grupos**" % (esp, n))

        st.markdown("### Grupos")
        st.dataframe([{
            "Curso": _limpio(c.get("NOM_CURSO")),
            "Especialidad": _especialidad(c),
            "Periodo": str(c.get("PERIODO", "")).strip(),
            "Inicio": str(c.get("F_INICIO", ""))[:10],
            "Término": str(c.get("F_TERMINO", ""))[:10],
            "Horas": str(c.get("HRS_CURSO", "")).strip(),
            "Inscritos": por_curso.get(str(c.get("CLAVE_CURS", "")).strip(), 0),
        } for c in elegidos], use_container_width=True, hide_index=True)

    st.markdown("## Panorama de capacitación")
    st.caption("Grupos programados según su fecha, no por cierre de constancias.")
    terminados = en_curso = por_iniciar = 0
    tipos = Counter()
    for g in grupos:
        ini, fin = _fecha(g.get("inicio")), _fecha(g.get("fin") or g.get("termino"))
        if ini and fin:
            if hoy > fin:
                terminados += 1
            elif ini <= hoy <= fin:
                en_curso += 1
            else:
                por_iniciar += 1
        tipo = _sin_acentos(g.get("tipo"))
        etiqueta = ("Extensión" if "extension" in tipo else
                    "Repositorio" if "repositorio" in tipo else
                    "Regulares" if "regular" in tipo else "Otros")
        tipos[etiqueta] += 1
    m = st.columns(4)
    m[0].metric("Total de cursos programados", len(grupos))
    m[1].metric("Ya terminaron", terminados)
    m[2].metric("En curso", en_curso)
    m[3].metric("Faltan por terminar", en_curso + por_iniciar)
    for etiqueta in ("Extensión", "Regulares", "Repositorio", "Otros"):
        if tipos.get(etiqueta):
            st.write("%s: **%d cursos**" % (etiqueta, tipos[etiqueta]))
