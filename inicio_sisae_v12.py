"""ATRIO · Inicio SISAE premium V12.

Solo lectura: no modifica datos, ZIP ni documentos. En pantalla van conteos
y datos de grupos; nunca datos personales de alumnos.
"""
import calendar as _calendar
import html
import io
import unicodedata
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

VERSION = "Inicio SISAE · V12"
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

CSS = """
<style>
:root{--marfil:#faf7f1;--papel:#fffdf9;--tinta:#2f2a26;--suave:#7a7067;--linea:#e7ddd0;--dorado:#b08d57;--arena:#f3e7dc;--gris:#efeae3}
.stApp{background:var(--marfil)}
[data-testid="stMainBlockContainer"]{max-width:1180px;padding-top:1.2rem}
h1,h2,h3{color:var(--tinta)!important;letter-spacing:-.02em}
.atrio-hero{background:linear-gradient(135deg,#fffdf9,#f3e7dc);border:1px solid var(--linea);border-left:6px solid var(--dorado);border-radius:20px;padding:26px 30px;box-shadow:0 10px 28px rgba(80,64,45,.08);margin-bottom:18px}
.atrio-eyebrow{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--dorado);font-weight:700}
.atrio-hero h1{font-family:Georgia,serif;font-size:38px;margin:6px 0 4px}
.atrio-hero p{color:var(--suave);margin:0;font-size:16px}
.atrio-card{background:var(--papel);border:1px solid var(--linea);border-radius:16px;padding:16px 18px;box-shadow:0 6px 18px rgba(80,64,45,.06);height:100%}
.atrio-card .n{font-family:Georgia,serif;font-size:32px;color:var(--tinta);line-height:1}
.atrio-card .l{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--suave);margin-top:6px}
.atrio-card .s{font-size:13px;color:var(--suave);margin-top:4px}
.atrio-cal{background:var(--papel);border:1px solid var(--linea);border-radius:16px;padding:14px}
.atrio-cal table{width:100%;border-collapse:separate;border-spacing:3px}
.atrio-cal th{color:var(--suave);font-size:11px;text-transform:uppercase}
.atrio-cal td{text-align:center;padding:6px 2px;border-radius:8px;color:var(--tinta)}
.atrio-cal td.hoy{background:var(--dorado);color:white;font-weight:800}
.atrio-bar{height:8px;background:var(--gris);border-radius:99px;overflow:hidden}
.atrio-bar i{display:block;height:100%;background:var(--dorado);border-radius:99px}
[data-testid="stMetric"]{background:var(--papel);border:1px solid var(--linea);border-radius:16px;padding:14px 16px;box-shadow:0 6px 18px rgba(80,64,45,.05)}
[data-testid="stMetricValue"]{font-family:Georgia,serif;color:var(--tinta)}
[data-testid="stSelectbox"] label{color:var(--suave)!important;font-weight:600}
</style>
"""
def _estilo():
    st.markdown(CSS, unsafe_allow_html=True)
def _tarjeta(col, numero, etiqueta, nota=""):
    col.markdown(f"<div class='atrio-card'><div class='n'>{numero:,}</div><div class='l'>{html.escape(etiqueta)}</div><div class='s'>{html.escape(nota)}</div></div>", unsafe_allow_html=True)


def _texto(valor, pendiente="Por verificar"):
    """Texto limpio en UTF-8; repara mojibake solo si la conversión es íntegra."""
    texto = str(valor or "").strip()
    for _ in range(2):
        if not any(x in texto for x in ("Ã", "Â", "â€", "�")):
            break
        try:
            reparado = texto.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
        if "�" in reparado:
            break
        texto = reparado
    texto = unicodedata.normalize("NFC", texto).replace("\x00", "").strip()
    return texto or pendiente


def _fecha(valor):
    texto = str(valor or "").strip()
    for fmt in ("%Y%m%d", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto[:10], fmt).date()
        except ValueError:
            continue
    return None


def _fecha_texto(valor):
    fecha = _fecha(valor)
    return fecha.strftime("%d/%m/%Y") if fecha else "Por verificar"


def _saludo():
    hora = datetime.now(ZoneInfo("America/Mexico_City")).hour
    return "Buenos días" if hora < 12 else "Buenas tardes" if hora < 20 else "Buenas noches"


def _calendario_simple(hoy):
    dias_mes = _calendar.monthrange(hoy.year, hoy.month)[1]
    faltan = dias_mes - hoy.day
    izq, der = st.columns([2.2, 1])
    with izq:
        st.markdown(
            "<div class='atrio-hero'><div class='atrio-eyebrow'>Jefatura de Capacitación · CECATI 31 · " + VERSION + "</div>"
            f"<h1>{_saludo()}, Esperanza</h1>"
            f"<p>Hoy es {DIAS[hoy.weekday()]} {hoy.day} de {MESES[hoy.month-1]} de {hoy.year}. "
            f"Día {hoy.day} de {dias_mes} del mes · faltan {faltan} días para terminarlo.</p></div>",
            unsafe_allow_html=True)
    with der:
        semanas = _calendar.monthcalendar(hoy.year, hoy.month)
        filas = []
        for semana in semanas:
            celdas = []
            for dia in semana:
                if dia == 0: celdas.append("<td></td>")
                elif dia == hoy.day: celdas.append(f"<td class='hoy'>{dia}</td>")
                else: celdas.append(f"<td>{dia}</td>")
            filas.append("<tr>" + "".join(celdas) + "</tr>")
        st.markdown("<div class='atrio-cal'><div class='atrio-eyebrow'>" + MESES[hoy.month-1].title() + f" {hoy.year}</div><table><tr>" + "".join(f"<th>{d[:2]}</th>" for d in DIAS) + "</tr>" + "".join(filas) + "</table></div>", unsafe_allow_html=True)


def _panorama_programacion(grupos, hoy):
    grupos = list(grupos or [])
    terminados = en_curso = por_iniciar = sin_fecha = 0
    por_tipo = defaultdict(Counter)
    for grupo in grupos:
        inicio, fin = _fecha(grupo.get("inicio")), _fecha(grupo.get("fin"))
        if not inicio or not fin:
            estado, sin_fecha = "sin_fecha", sin_fecha + 1
        elif fin < hoy:
            estado, terminados = "terminados", terminados + 1
        elif inicio > hoy:
            estado, por_iniciar = "por_iniciar", por_iniciar + 1
        else:
            estado, en_curso = "en_curso", en_curso + 1
        tipo = _texto(grupo.get("tipo"), "Tipo por verificar")
        por_tipo[tipo][estado] += 1
        por_tipo[tipo]["total"] += 1
    st.markdown("### Panorama de capacitación")
    st.caption("Fuente: programación activa de ATRIO. Terminado = fecha de término anterior a hoy.")
    cols = st.columns(4)
    _tarjeta(cols[0], len(grupos), "Grupos programados")
    _tarjeta(cols[1], terminados, "Ya terminaron")
    _tarjeta(cols[2], en_curso, "En curso")
    _tarjeta(cols[3], por_iniciar, "Por iniciar")
    if sin_fecha:
        st.caption(f"{sin_fecha} grupos con fechas por verificar; no se clasificaron por avance.")
    if por_tipo:
        st.dataframe(
            [{"Tipo": tipo, "Total": c["total"], "Terminados": c["terminados"],
              "En curso": c["en_curso"], "Por iniciar": c["por_iniciar"],
              "Fechas por verificar": c["sin_fecha"]}
             for tipo, c in sorted(por_tipo.items())],
            hide_index=True, width="stretch")


def _cargar_sisae():
    """Lee el corte activo sin tocarlo. Devuelve (grupos, inscripciones, nombres_esp, fecha_corte)."""
    import centro as C
    ruta = C.RES / "SISAE.zip"
    if not ruta.is_file():
        return None
    raw = ruta.read_bytes()
    tablas = C.sisae_bytes(raw)
    nombres = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        mapa = {Path(n.strip()).name.upper(): n for n in z.namelist()}
        if "ESP.DBF" in mapa:
            for fila in C.dbf(z.read(mapa["ESP.DBF"])):
                clave = (str(fila.get("CLV_AREA", "")).strip(),
                         str(fila.get("CLV_ESP", "")).strip())
                nombre = _texto(fila.get("NOM_ESP"), "")
                if all(clave) and nombre:
                    nombres.setdefault(clave, set()).add(nombre)
    digest = C.sha(raw)
    fecha = ""
    try:
        fecha = str((C.setting("corte_" + digest, {}) or {}).get("date") or "")
    except Exception:
        fecha = ""
    if not fecha:
        try:
            import cortes
            fecha = str(cortes.KNOWN.get(digest, ""))
        except Exception:
            fecha = ""
    return tablas["PROG_CURSOS1.DBF"], tablas["INSCRIPCION.DBF"], nombres, fecha


def _nombre_especialidad(fila, nombres):
    clave = (str(fila.get("CLV_AREA", "")).strip(), str(fila.get("CLV_ESP", "")).strip())
    opciones = nombres.get(clave) or set()
    if len(opciones) == 1:
        return next(iter(opciones))
    codigo = "-".join(x for x in clave if x) or "sin clave"
    if len(opciones) > 1:
        return f"Nombre por verificar (código {codigo}; el catálogo trae más de un nombre)"
    return f"Nombre por verificar (código {codigo})"


def _panorama_sisae():
    st.markdown("### Panorama SISAE")
    try:
        cargado = _cargar_sisae()
    except Exception:
        st.warning("No se pudo leer el corte SISAE activo. Revisa el ZIP en SISAE · Cortes; no se muestran cifras.")
        return
    if cargado is None:
        st.info("Sin corte SISAE cargado. Importa el ZIP en SISAE · Cortes para ver cursos dados de alta y alumnos inscritos.")
        return
    grupos, inscripciones, nombres, fecha_corte = cargado
    st.caption(
        "Fuente: corte SISAE activo importado en ATRIO"
        + (f" · fecha del corte: {_fecha_texto(fecha_corte)}" if fecha_corte else " · fecha del corte por verificar")
        + ". Periodo = periodo de inicio del grupo en SISAE. Inscripciones = filas; alumnos únicos = personas sin repetir."
    )
    por_grupo = Counter(str(x.get("CLV_CURSO", "")).strip() for x in inscripciones)
    for fila in grupos:
        fila["_inscritos"] = por_grupo.get(str(fila.get("CLAVE_CURS", "")).strip(), 0)
        fila["_especialidad"] = _nombre_especialidad(fila, nombres)
        fila["_periodo"] = _texto(fila.get("PERIODO"), "Por verificar")

    periodos = sorted({f["_periodo"] for f in grupos})
    especialidades = sorted({f["_especialidad"] for f in grupos})
    col1, col2 = st.columns(2)
    periodo = col1.selectbox("Filtrar por periodo de inicio", ["Todos"] + periodos, key="v12_periodo")
    especialidad = col2.selectbox("Filtrar por especialidad", ["Todas"] + especialidades, key="v12_especialidad")
    seleccion = [f for f in grupos
                 if (periodo == "Todos" or f["_periodo"] == periodo)
                 and (especialidad == "Todas" or f["_especialidad"] == especialidad)]
    claves = {str(f.get("CLAVE_CURS", "")).strip() for f in seleccion}
    filas_sel = [x for x in inscripciones if str(x.get("CLV_CURSO", "")).strip() in claves]
    unicos = len({str(x.get("ID_ALUMNO", "")).strip() or str(x.get("CURP", "")).strip()
                  for x in filas_sel if str(x.get("ID_ALUMNO", "")).strip() or str(x.get("CURP", "")).strip()})
    con_alumnos = sum(1 for f in seleccion if f["_inscritos"] > 0)
    cols = st.columns(5)
    _tarjeta(cols[0], len(seleccion), "Cursos dados de alta", "en SISAE")
    _tarjeta(cols[1], con_alumnos, "Grupos con alumnos")
    _tarjeta(cols[2], len(seleccion)-con_alumnos, "Grupos sin alumnos")
    _tarjeta(cols[3], len(filas_sel), "Alumnos inscritos", "inscripciones")
    _tarjeta(cols[4], unicos, "Alumnos únicos", "sin repetir")
    if len(seleccion) != len(grupos):
        st.caption(f"Filtro activo: {len(seleccion)} de {len(grupos)} grupos del corte.")

    izq, der = st.columns(2)
    with izq:
        st.markdown("#### Por periodo de inicio")
        conteo = Counter(f["_periodo"] for f in seleccion)
        insc = Counter()
        for f in seleccion:
            insc[f["_periodo"]] += f["_inscritos"]
        st.dataframe([{"Periodo": p, "Grupos": conteo[p], "Inscripciones": insc[p]}
                      for p in sorted(conteo)], hide_index=True, width="stretch")
    with der:
        st.markdown("#### Por especialidad")
        conteo = Counter(f["_especialidad"] for f in seleccion)
        insc = Counter()
        for f in seleccion:
            insc[f["_especialidad"]] += f["_inscritos"]
        st.dataframe([{"Especialidad": e, "Grupos": conteo[e], "Inscripciones": insc[e]}
                      for e in sorted(conteo)], hide_index=True, width="stretch")

    with st.expander(f"Detalle de grupos ({len(seleccion)})"):
        st.dataframe(
            [{"Grupo": _texto(f.get("CLAVE_CURS")), "Curso": _texto(f.get("NOM_CURSO")),
              "Docente": _texto(f.get("DOC_NOM")), "Periodo": f["_periodo"],
              "Especialidad": f["_especialidad"], "Inicio": _fecha_texto(f.get("F_INICIO")),
              "Término": _fecha_texto(f.get("F_TERMINO")), "Horas": _texto(f.get("HRS_CURSO")),
              "Inscritos": f["_inscritos"]}
             for f in sorted(seleccion, key=lambda x: str(x.get("CLAVE_CURS", "")))],
            hide_index=True, width="stretch")


def render(grupos, hoy, **_kwargs):
    hoy = hoy if isinstance(hoy, date) else (_fecha(hoy) or date.today())
    _estilo()
    _calendario_simple(hoy)
    st.divider()
    _panorama_sisae()
    st.divider()
    _panorama_programacion(grupos, hoy)
