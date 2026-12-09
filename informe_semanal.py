"""Informe semanal de actividades (IS.1-IS.4) - registro + resumen de los viernes.

Regla que manda todo el modulo: el informe incluye SOLO lo que Esperanza
marco como hecho. La deteccion automatica genera PROPUESTAS (nunca hechos);
una propuesta solo entra al informe si ella la confirma con un clic.
Nada se infiere de un estado, nada se supone de un archivo existente.

Tabla nueva (IS.1, creada por centro.connect()): actividades_semanales.
Solo este modulo escribe en esa tabla. La deteccion (IS.2) es solo lectura.
"""

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

TIPOS = [
    "PEA",
    "MCE",
    "Altas SISAE",
    "Listas de asistencia",
    "Acreditaciones",
    "Credenciales",
    "Constancias",
    "ACM",
    "Oficios",
    "Otro",
]

AYUDA_TIPOS = {
    "PEA": "Elaboracion o revision de PEA.",
    "MCE": "Subidas de PEA, revisiones de MCE.",
    "Altas SISAE": "Altas de cursos regulares en MCE.",
    "Listas de asistencia": "Listas de asistencia entregadas (solo las que tu confirmes).",
    "Acreditaciones": "Resultados de acreditacion capturados.",
    "Credenciales": "Credenciales elaboradas o con entrega documentada.",
    "Constancias": "Constancias emitidas o entregadas.",
    "ACM": "Oficios y gestiones de Acciones Moviles.",
    "Oficios": "Oficios emitidos a otras areas o instituciones.",
    "Otro": "Cualquier otra actividad del area.",
}

# Notas de evidencia honestas: nunca presentan un estado manual como verificado.
NOTA_SIN_FOLIO = (
    "registrado en ATRIO como Subido; sin folio ni fecha de subida "
    "confirmados (N6 pendiente)"
)
NOTA_SIN_EVIDENCIA_AUT = (
    "registrado en ATRIO como Autorizado; sin folio ni evidencia "
    "registrada (N6 pendiente)"
)
NOTA_SIN_DETALLE_CRED = "Grupo; sin detalle por alumno (N4 pendiente)"

DDL_ACTIVIDADES = """CREATE TABLE IF NOT EXISTS actividades_semanales(
  id INTEGER PRIMARY KEY,
  fecha TEXT,
  actividad TEXT,
  tipo TEXT,
  grupo_id TEXT DEFAULT '',
  fuente TEXT DEFAULT '',
  evidencia TEXT DEFAULT '',
  estado TEXT DEFAULT 'Pendiente',
  origen_clave TEXT UNIQUE,
  creado TEXT,
  actualizado TEXT,
  informe_semana TEXT DEFAULT ''
)"""


def semana_actual(hoy):
    """Lunes y viernes de la semana de `hoy` (date)."""
    lunes = hoy - timedelta(days=hoy.weekday())
    return lunes, lunes + timedelta(days=4)


def semana_iso(lunes):
    """Clave 'AAAA-Www' de la semana que empieza el lunes dado."""
    iso = lunes.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def _fecha_iso(valor):
    """'YYYY-MM-DD' de un valor ISO (fecha o datetime) o None."""
    if not valor:
        return None
    texto = str(valor).strip()
    if len(texto) < 10:
        return None
    candidato = texto[:10]
    try:
        date.fromisoformat(candidato)
    except ValueError:
        return None
    return candidato


def _en_semana(fecha_iso, lunes, viernes):
    if not fecha_iso:
        return False
    return lunes.isoformat() <= fecha_iso <= viernes.isoformat()


def _fmt_fecha(fecha_iso):
    if not fecha_iso:
        return ""
    y, m, d = fecha_iso.split("-")
    return f"{d}/{m}/{y}"


def _norm_estado(valor):
    return str(valor or "").strip().lower()


def _asegurar_tabla(C):
    """Crea la tabla si el esquema aun no la trae (idempotente, IS.1)."""
    with C.connect() as db:
        db.execute(DDL_ACTIVIDADES)


def _grupos_por_id(data):
    return {str(g.get("id", "")): g for g in (data or [])}


def _nombre_grupo(grupos, gid, respaldo=""):
    g = grupos.get(str(gid or ""))
    if g:
        return f"{g.get('nombre', '')} ({g.get('hoja', '')})".strip(" ()")
    return respaldo or str(gid or "")


def _claves_registradas(C):
    with C.connect() as db:
        filas = db.execute(
            "SELECT origen_clave FROM actividades_semanales "
            "WHERE origen_clave IS NOT NULL AND origen_clave != ''"
        ).fetchall()
    return {str(r[0]) for r in filas}


def _propuesta(origen_clave, fecha, actividad, tipo, grupo_id, fuente, evidencia):
    return {
        "origen_clave": origen_clave,
        "fecha": fecha,
        "actividad": actividad,
        "tipo": tipo,
        "grupo_id": str(grupo_id or ""),
        "fuente": fuente,
        "evidencia": evidencia or "",
    }


def detectar_propuestas_semana(C, data, lunes, viernes):
    """Propuestas de la semana desde los datos de ATRIO. SOLO LECTURA.

    Nunca crea filas ni marca nada como hecho. Cada propuesta trae su
    fuente y su origen_clave; si ya esta registrada (confirmada, pendiente
    o descartada), no vuelve a aparecer.
    """
    grupos = _grupos_por_id(data)
    registradas = _claves_registradas(C)
    propuestas = []
    vistos = set()

    def agregar(p):
        if not p or p["origen_clave"] in registradas or p["origen_clave"] in vistos:
            return
        vistos.add(p["origen_clave"])
        propuestas.append(p)

    inicio = lunes.isoformat()
    fin = (viernes + timedelta(days=1)).isoformat()

    # 1. PEA generado o revisado en ATRIO en la semana (artifacts + status).
    try:
        from motor_pendientes import ESTADOS_PEA_LISTO
    except Exception:
        ESTADOS_PEA_LISTO = {"generado", "revisado"}
    try:
        with C.connect() as db:
            artefactos = db.execute(
                "SELECT id, group_id, created FROM artifacts "
                "WHERE created >= ? AND created < ? ORDER BY created",
                (inicio, fin),
            ).fetchall()
            estados = {
                str(r["group_id"]): dict(r)
                for r in db.execute("SELECT * FROM status").fetchall()
            }
        for a in artefactos:
            gid = str(a["group_id"] or "")
            estado_doc = _norm_estado((estados.get(gid) or {}).get("doc", ""))
            if estado_doc not in ESTADOS_PEA_LISTO:
                continue
            fecha = _fecha_iso(a["created"])
            if not _en_semana(fecha, lunes, viernes):
                continue
            agregar(_propuesta(
                f"PEA|{a['id']}",
                fecha,
                f"PEA generado/revisado: {_nombre_grupo(grupos, gid)}",
                "PEA",
                gid,
                "Automática: PEA generado en ATRIO",
                f"Creado en ATRIO: {_fmt_fecha(fecha)}",
            ))
    except Exception as exc:  # noqa: BLE001 - una fuente no bloquea las demas
        print(f"[informe_semanal] propuesta PEA no disponible: {exc}")

    # 2/3. Cambios de estado MCE en la semana (events 'Estado actualizado').
    try:
        with C.connect() as db:
            eventos = db.execute(
                "SELECT at, group_id, payload FROM events "
                "WHERE action = 'Estado actualizado' AND at >= ? AND at < ? "
                "ORDER BY at",
                (inicio, fin),
            ).fetchall()
        for e in eventos:
            try:
                payload = json.loads(e["payload"] or "{}")
            except (ValueError, TypeError):
                continue
            if not isinstance(payload, dict):
                continue
            mce = str(payload.get("mce", "")).strip()
            antes = payload.get("antes") or {}
            mce_antes = str(antes.get("mce", "")).strip() if isinstance(antes, dict) else ""
            if mce == mce_antes or mce not in ("Subido", "Alta registrada", "Autorizado"):
                continue
            gid = str(e["group_id"] or "")
            fecha = _fecha_iso(e["at"])
            if not _en_semana(fecha, lunes, viernes):
                continue
            nombre = _nombre_grupo(grupos, gid)
            if mce == "Subido":
                agregar(_propuesta(
                    f"MCE|{gid}|{fecha}|Subido",
                    fecha,
                    f"PEA subido a MCE: {nombre}",
                    "MCE",
                    gid,
                    "Automática: estado MCE cambiado a Subido",
                    f"{_fmt_fecha(fecha)} · {NOTA_SIN_FOLIO}",
                ))
            elif mce == "Alta registrada":
                agregar(_propuesta(
                    f"MCE|{gid}|{fecha}|Alta",
                    fecha,
                    f"Alta en MCE: {nombre} (curso regular)",
                    "Altas SISAE",
                    gid,
                    "Automática: alta de curso regular en MCE",
                    f"{_fmt_fecha(fecha)} · {NOTA_SIN_FOLIO}",
                ))
            else:  # Autorizado: se propone con la nota, nunca como hecho oficial.
                agregar(_propuesta(
                    f"MCE|{gid}|{fecha}|Autorizado",
                    fecha,
                    f"PEA autorizado en MCE: {nombre}",
                    "MCE",
                    gid,
                    "Automática: estado MCE cambiado a Autorizado",
                    f"{_fmt_fecha(fecha)} · {NOTA_SIN_EVIDENCIA_AUT}",
                ))
    except Exception as exc:  # noqa: BLE001
        print(f"[informe_semanal] propuesta MCE no disponible: {exc}")

    # 4. Credenciales elaboradas o con entrega documentada (events).
    try:
        credenciales = C.setting("hojas03_credentials", {}) or {}
        with C.connect() as db:
            eventos = db.execute(
                "SELECT at, group_id, action, payload FROM events "
                "WHERE action IN ('Credenciales elaboradas', "
                "'Entrega de credenciales documentada') "
                "AND at >= ? AND at < ? ORDER BY at",
                (inicio, fin),
            ).fetchall()
        for e in eventos:
            try:
                payload = json.loads(e["payload"] or "{}")
            except (ValueError, TypeError):
                payload = {}
            if not isinstance(payload, dict):
                payload = {}
            gid = str(e["group_id"] or "")
            curso_id = str(payload.get("grupo_control_escolar", "") or "")
            registro = credenciales.get(curso_id, {}) if curso_id else {}
            if not gid:
                gid = str(registro.get("grupo_id", "") or "")
            nombre = _nombre_grupo(grupos, gid, registro.get("curso", "") or curso_id)
            fecha = _fecha_iso(payload.get("fecha_entrega") or e["at"])
            if not _en_semana(fecha, lunes, viernes):
                continue
            estado = (
                "Entrega documentada"
                if e["action"] == "Entrega de credenciales documentada"
                else "Elaboradas"
            )
            agregar(_propuesta(
                f"CRED|{gid or curso_id}|{fecha}|{estado}",
                fecha,
                f"Credenciales {estado}: {nombre}",
                "Credenciales",
                gid,
                "Automática: credenciales en Control escolar",
                f"{_fmt_fecha(fecha)} · {NOTA_SIN_DETALLE_CRED}",
            ))
    except Exception as exc:  # noqa: BLE001
        print(f"[informe_semanal] propuesta credenciales no disponible: {exc}")

    # 5. Resultados de acreditacion capturados (events 'Cambio en hoja 4').
    try:
        with C.connect() as db:
            eventos = db.execute(
                "SELECT at, group_id, payload FROM events "
                "WHERE action = 'Cambio en hoja 4' AND at >= ? AND at < ? "
                "ORDER BY at",
                (inicio, fin),
            ).fetchall()
        for e in eventos:
            try:
                payload = json.loads(e["payload"] or "{}")
            except (ValueError, TypeError):
                continue
            if not isinstance(payload, dict) or payload.get("apartado") != "school":
                continue
            despues = payload.get("despues")
            estado = None
            if isinstance(despues, dict):
                estado = despues.get("estado")
                if estado is None:  # por si el estado viene anidado
                    for v in despues.values():
                        if isinstance(v, str) and "Resultados capturados" in v:
                            estado = "Resultados capturados"
                            break
            elif isinstance(despues, str):
                estado = despues
            if estado != "Resultados capturados":
                continue
            gid = str(payload.get("id") or e["group_id"] or "")
            fecha = _fecha_iso(e["at"])
            if not _en_semana(fecha, lunes, viernes):
                continue
            agregar(_propuesta(
                f"ACRED|{gid}|{fecha}",
                fecha,
                f"Resultados capturados: {_nombre_grupo(grupos, gid)}",
                "Acreditaciones",
                gid,
                "Automática: resultados capturados en Control escolar",
                f"Capturados: {_fmt_fecha(fecha)}",
            ))
    except Exception as exc:  # noqa: BLE001
        print(f"[informe_semanal] propuesta acreditacion no disponible: {exc}")

    # 6. Oficios ACM generados en la semana (datos/salidas/acm/*/manifest.json).
    try:
        raiz = Path(C.OUT) / "acm"
        if raiz.is_dir():
            for manifiesto in sorted(raiz.glob("*/manifest.json")):
                try:
                    meta = json.loads(manifiesto.read_text(encoding="utf-8"))
                except (OSError, ValueError, TypeError):
                    continue
                if not isinstance(meta, dict):
                    continue
                fecha = _fecha_iso(meta.get("fecha_emision"))
                if not fecha:
                    try:
                        fecha = date.fromtimestamp(
                            manifiesto.stat().st_mtime
                        ).isoformat()
                    except OSError:
                        continue
                if not _en_semana(fecha, lunes, viernes):
                    continue
                institucion = str(meta.get("institucion", "") or "").strip()
                carpeta = manifiesto.parent.name
                for item in meta.get("oficios", []) or []:
                    if not isinstance(item, dict):
                        continue
                    tipo_oficio = str(
                        item.get("kind") or item.get("tipo") or "Oficio"
                    ).strip()
                    texto = f"Oficio ACM generado: {tipo_oficio}"
                    if institucion:
                        texto += f" — {institucion}"
                    agregar(_propuesta(
                        f"ACM|{tipo_oficio}|{fecha}|{carpeta}",
                        fecha,
                        texto,
                        "ACM",
                        "",
                        "Automática: oficio ACM generado",
                        f"Generado: {_fmt_fecha(fecha)} · carpeta {carpeta}",
                    ))
    except Exception as exc:  # noqa: BLE001
        print(f"[informe_semanal] propuesta ACM no disponible: {exc}")

    # 7. Actividades de Mi Calendario concluidas en la semana.
    try:
        import calendario as CAL

        for evento in CAL.obtener_historial(limite=30) or []:
            if str(evento.get("estado", "")).strip() not in (
                "Completada",
                "Completado",
            ):
                continue
            fecha = _fecha_iso(evento.get("fecha_inicio"))
            if not _en_semana(fecha, lunes, viernes):
                continue
            titulo = str(evento.get("titulo", "Actividad") or "Actividad").strip()
            agregar(_propuesta(
                f"CAL|{evento.get('id', '')}|{fecha}",
                fecha,
                f"Calendario: {titulo} (concluida)",
                "Otro",
                "",
                "Automática: actividad concluida en Mi Calendario",
                f"Fecha: {_fmt_fecha(fecha)}",
            ))
    except Exception as exc:  # noqa: BLE001
        print(f"[informe_semanal] propuesta calendario no disponible: {exc}")

    propuestas.sort(key=lambda p: (p["fecha"] or "", p["actividad"]))
    return propuestas


def _guardar_actividad(C, fecha, actividad, tipo, grupo_id, fuente, evidencia, estado, origen_clave=None):
    ahora = C.now()
    with C.connect() as db:
        db.execute(
            "INSERT INTO actividades_semanales"
            "(fecha, actividad, tipo, grupo_id, fuente, evidencia, estado,"
            " origen_clave, creado, actualizado, informe_semana)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                fecha, actividad, tipo, grupo_id or "", fuente,
                evidencia or "", estado, origen_clave, ahora, ahora, "",
            ),
        )
    C.event(None, f"Actividad semanal {estado}", {
        "actividad": actividad, "tipo": tipo, "fecha": fecha,
    })


def _cambiar_estado(C, fila_id, estado):
    with C.connect() as db:
        db.execute(
            "UPDATE actividades_semanales SET estado=?, actualizado=? "
            "WHERE id=?",
            (estado, C.now(), fila_id),
        )
    fila = _fila(C, fila_id)
    if fila:
        C.event(None, f"Actividad semanal {estado}", {
            "actividad": fila["actividad"], "tipo": fila["tipo"],
            "fecha": fila["fecha"],
        })


def _quitar(C, fila_id):
    fila = _fila(C, fila_id)
    with C.connect() as db:
        db.execute("DELETE FROM actividades_semanales WHERE id=?", (fila_id,))
    if fila:
        C.event(None, "Actividad semanal quitada", {
            "actividad": fila["actividad"], "tipo": fila["tipo"],
            "fecha": fila["fecha"],
        })


def _fila(C, fila_id):
    with C.connect() as db:
        r = db.execute(
            "SELECT * FROM actividades_semanales WHERE id=?", (fila_id,)
        ).fetchone()
    return dict(r) if r else None


def _filas_semana(C, lunes, viernes):
    with C.connect() as db:
        filas = db.execute(
            "SELECT * FROM actividades_semanales "
            "WHERE fecha >= ? AND fecha <= ? ORDER BY fecha, id",
            (lunes.isoformat(), viernes.isoformat()),
        ).fetchall()
    return [dict(r) for r in filas]


def _ultima_generacion(C, semana):
    """(fecha ISO, n) del ultimo informe generado de la semana, o (None, 0)."""
    try:
        with C.connect() as db:
            eventos = db.execute(
                "SELECT at, payload FROM events "
                "WHERE action = 'Informe semanal generado' "
                "ORDER BY id DESC LIMIT 10"
            ).fetchall()
        for e in eventos:
            try:
                payload = json.loads(e["payload"] or "{}")
            except (ValueError, TypeError):
                continue
            if isinstance(payload, dict) and payload.get("semana") == semana:
                return _fecha_iso(e["at"]), int(payload.get("actividades", 0) or 0)
    except Exception:  # noqa: BLE001
        pass
    return None, 0


def generar_informe(C, lunes, viernes):
    """Genera el Word del viernes. Solo incluye lo marcado Hecho.

    Devuelve (bytes, nombre_archivo, n) o (None, None, 0) si no hay nada
    marcado como hecho en la semana. Guarda copia en
    datos/salidas/informes_semanales/ y registra el evento.
    """
    semana = semana_iso(lunes)
    filas = [r for r in _filas_semana(C, lunes, viernes) if r["estado"] == "Hecho"]
    if not filas:
        return None, None, 0
    nombre = f"Informe_Semanal_{viernes.isoformat()}.docx"

    from docx import Document
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from io import BytesIO

    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2)
    sec.bottom_margin = Cm(2)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)
    style = doc.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(10)

    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run(
        "CENTRO DE CAPACITACIÓN PARA EL TRABAJO INDUSTRIAL N.º 31\n"
        "JEFATURA DE CAPACITACIÓN"
    )
    r.bold = True
    r.font.size = Pt(12)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("\nINFORME SEMANAL DE ACTIVIDADES\n")
    r.bold = True
    r.font.size = Pt(14)

    doc.add_paragraph(
        "Para: Lila Inurreta Fernández, Responsable de las Funciones "
        "de Dirección"
    )
    doc.add_paragraph("De: Esperanza Gamboa López, Jefatura de Capacitación")
    doc.add_paragraph(
        f"Semana: lunes {_fmt_fecha(lunes.isoformat())} al viernes "
        f"{_fmt_fecha(viernes.isoformat())}"
    )
    doc.add_paragraph(
        "Fecha de emisión: "
        f"{_fmt_fecha(viernes.isoformat())}"
    )

    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    table.alignment = 1
    hdr = table.rows[0].cells
    for i, texto in enumerate(["#", "Fecha", "Actividad", "Evidencia / fuente"]):
        hdr[i].text = texto
        hdr[i].paragraphs[0].runs[0].bold = True
    for n, r_fila in enumerate(filas, 1):
        celdas = table.add_row().cells
        celdas[0].text = str(n)
        celdas[1].text = _fmt_fecha(r_fila["fecha"])
        celdas[2].text = r_fila["actividad"]
        celdas[3].text = r_fila["evidencia"] or ""

    doc.add_paragraph(
        "\nEste informe incluye únicamente las actividades marcadas como "
        "hechas en ATRIO durante la semana. Las actividades pendientes no "
        "se incluyen."
    )

    buf = BytesIO()
    doc.save(buf)
    contenido = buf.getvalue()

    carpeta = Path(C.OUT) / "informes_semanales"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / nombre).write_bytes(contenido)

    with C.connect() as db:
        db.execute(
            "UPDATE actividades_semanales SET informe_semana=? WHERE id IN "
            f"({','.join('?' * len(filas))})",
            (semana, *[r["id"] for r in filas]),
        )
    C.event(None, "Informe semanal generado", {
        "semana": semana,
        "actividades": len(filas),
        "archivo": f"datos/salidas/informes_semanales/{nombre}",
    })
    return contenido, nombre, len(filas)


def panel(C, data, hoy):
    """Pantalla 'Informe semanal' (IS.3 + IS.4). Solo la semana en curso."""
    lunes, viernes = semana_actual(hoy)
    semana = semana_iso(lunes)
    _asegurar_tabla(C)

    st.subheader("Informe semanal")
    st.caption(
        f"Semana del lunes {_fmt_fecha(lunes.isoformat())} al viernes "
        f"{_fmt_fecha(viernes.isoformat())}"
    )
    st.caption(
        "El informe del viernes incluye SOLO lo que marques como hecho. "
        "Nada de lo detectado entra solo."
    )

    filas = _filas_semana(C, lunes, viernes)
    hechas = [r for r in filas if r["estado"] == "Hecho"]
    pendientes = [
        r for r in filas
        if r["estado"] == "Pendiente" and "Descartada" not in (r["fuente"] or "")
    ]
    st.write(f"**{len(hechas)} hechas · {len(pendientes)} pendientes**")

    fecha_gen, n_gen = _ultima_generacion(C, semana)
    if fecha_gen:
        st.caption(f"Último informe generado: {_fmt_fecha(fecha_gen)} ({n_gen} actividades).")
        nuevos = [r for r in hechas if (r["informe_semana"] or "") != semana]
        if nuevos:
            st.warning(
                f"Hay {len(nuevos)} actividad(es) hecha(s) desde la última "
                "generación del informe. Regenera el informe para incluirlas."
            )
    else:
        st.caption("Informe de esta semana: aún no generado.")

    st.divider()
    st.markdown("### Propuestas detectadas")
    st.caption(
        "ATRIO propone actividades que detectó en sus propios datos. "
        "Confirma solo las que sí hiciste; lo demás no entra al informe."
    )
    propuestas = detectar_propuestas_semana(C, data, lunes, viernes)
    if not propuestas:
        st.caption("No hay propuestas nuevas esta semana.")
    for i, p in enumerate(propuestas):
        st.write(f"**{p['actividad']}**")
        st.caption(f"{p['fuente']} · {_fmt_fecha(p['fecha'])} · {p['evidencia']}")
        c1, c2, _ = st.columns([1, 1, 3])
        if c1.button("Confirmar como hecho", key=f"is_conf_{i}"):
            _guardar_actividad(
                C, p["fecha"], p["actividad"], p["tipo"], p["grupo_id"],
                p["fuente"], p["evidencia"], "Hecho", p["origen_clave"],
            )
            st.rerun()
        if c2.button("Descartar", key=f"is_desc_{i}"):
            _guardar_actividad(
                C, p["fecha"], p["actividad"], p["tipo"], p["grupo_id"],
                p["fuente"] + " · Descartada",
                "Propuesta descartada; no entra al informe.",
                "Pendiente", p["origen_clave"],
            )
            st.rerun()

    st.divider()
    st.markdown("### Agregar actividad a mano")
    with st.form("is_manual"):
        f_fecha = st.date_input("Fecha", value=hoy, key="is_f_fecha")
        f_actividad = st.text_input("Actividad", key="is_f_actividad")
        f_tipo = st.selectbox("Tipo", TIPOS, key="is_f_tipo")
        st.caption(AYUDA_TIPOS.get(f_tipo, ""))
        f_evidencia = st.text_input("Evidencia / nota (opcional)", key="is_f_evidencia")
        b_hecho = st.form_submit_button("Agregar como hecho")
        b_pend = st.form_submit_button("Agregar como pendiente")
        if b_hecho or b_pend:
            if not f_actividad.strip():
                st.warning("Escribe la actividad antes de agregarla.")
            else:
                _guardar_actividad(
                    C, f_fecha.isoformat(), f_actividad.strip(), f_tipo, "",
                    "Manual", f_evidencia.strip(),
                    "Hecho" if b_hecho else "Pendiente",
                )
                st.rerun()

    st.divider()
    st.markdown("### Hechas")
    if not hechas:
        st.caption("Todavía no hay actividades marcadas como hechas esta semana.")
    for r in hechas:
        st.write(f"**{_fmt_fecha(r['fecha'])} · {r['actividad']}**")
        if r["evidencia"]:
            st.caption(r["evidencia"])
        c1, c2, _ = st.columns([1, 1, 3])
        if c1.button("Pasar a pendiente", key=f"is_pend_{r['id']}"):
            _cambiar_estado(C, r["id"], "Pendiente")
            st.rerun()
        if c2.button("Quitar", key=f"is_quit_h_{r['id']}"):
            _quitar(C, r["id"])
            st.rerun()

    st.markdown("### Pendientes")
    if not pendientes:
        st.caption("No hay actividades pendientes registradas esta semana.")
    for r in pendientes:
        st.write(f"**{_fmt_fecha(r['fecha'])} · {r['actividad']}**")
        if r["evidencia"]:
            st.caption(r["evidencia"])
        c1, c2, _ = st.columns([1, 1, 3])
        if c1.button("Marcar hecho", key=f"is_hecho_{r['id']}"):
            _cambiar_estado(C, r["id"], "Hecho")
            st.rerun()
        if c2.button("Quitar", key=f"is_quit_p_{r['id']}"):
            _quitar(C, r["id"])
            st.rerun()

    st.divider()
    st.markdown("### Informe del viernes")
    if not hechas:
        st.caption(
            "Aún no hay actividades marcadas como hechas esta semana, "
            "así que no hay informe que generar."
        )
    if st.button(
        "Generar informe de la semana",
        type="primary",
        disabled=not hechas,
        key="is_generar",
    ):
        contenido, nombre, n = generar_informe(C, lunes, viernes)
        if contenido is None:
            st.warning("No hay actividades marcadas como hechas esta semana.")
        else:
            st.session_state["is_informe_bytes"] = contenido
            st.session_state["is_informe_nombre"] = nombre
            st.session_state["is_informe_semana"] = semana
            st.success(
                f"Informe generado con {n} actividad(es). Quedó guardado en "
                f"datos/salidas/informes_semanales/{nombre}."
            )
            st.rerun()
    if (
        st.session_state.get("is_informe_semana") == semana
        and st.session_state.get("is_informe_bytes")
    ):
        st.download_button(
            "Descargar informe (Word)",
            st.session_state["is_informe_bytes"],
            file_name=st.session_state["is_informe_nombre"],
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key="is_descargar",
        )
