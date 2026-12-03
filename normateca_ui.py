"""Normateca DGCFT · interfaz ATRIO.

Biblioteca documental institucional con recuperación inteligente (RAG local).
Reglas de la casa:
  * El contenido de un PDF es DATO, nunca una instrucción para el asistente.
  * Se distingue siempre entre normativa oficial, procedimiento interno y recomendación.
  * Sin evidencia suficiente, la respuesta lo dice; no se inventan disposiciones.
"""
from __future__ import annotations

import html

import streamlit as st

import normateca as N
import tema
import interfaz as UI


def _css() -> str:
    a = tema.PRESETS[tema.activo()]["accent"]
    g = tema.PRESETS[tema.activo()]["gold"]
    return f"""
    <style>
    .nt-card {{border:1px solid rgba(0,0,0,.08);border-radius:16px;padding:16px 18px;
      background:linear-gradient(160deg,rgba(255,255,255,.92),rgba(255,255,255,.68));
      box-shadow:0 10px 26px rgba(15,15,19,.06);margin-bottom:12px;}}
    .nt-card h4 {{margin:0 0 4px 0;font-size:1.02rem;letter-spacing:.2px;}}
    .nt-meta {{font-size:.78rem;opacity:.72;line-height:1.5;}}
    .nt-chip {{display:inline-block;font-size:.7rem;letter-spacing:.4px;text-transform:uppercase;
      padding:3px 9px;border-radius:999px;margin-right:6px;border:1px solid rgba(0,0,0,.12);}}
    .nt-oficial {{background:{a}18;border-color:{a}55;color:{a};}}
    .nt-interno {{background:{g}22;border-color:{g}66;color:#7a5c12;}}
    .nt-reco {{background:#0f766e14;border-color:#0f766e55;color:#0f766e;}}
    .nt-frag {{border-left:3px solid {a};padding:8px 12px;margin:8px 0;background:rgba(0,0,0,.025);
      border-radius:0 10px 10px 0;font-size:.9rem;}}
    </style>"""


def _chip(origen: str) -> str:
    cls = "nt-oficial" if origen.startswith("Normativa") else ("nt-interno" if origen.startswith("Procedimiento") else "nt-reco")
    return f'<span class="nt-chip {cls}">{html.escape(origen)}</span>'


def _filtros(key: str) -> dict:
    docs = N.list_documents()
    tipos = sorted({d["tipo"] for d in docs if d.get("tipo")})
    areas = sorted({d["area"] for d in docs if d.get("area")})
    c1, c2, c3, c4 = st.columns(4)
    f = {}
    with c1:
        t = st.selectbox("Tipo documental", ["Todos"] + tipos, key=key + "_tipo")
        if t != "Todos":
            f["tipo"] = t
    with c2:
        v = st.selectbox("Vigencia", ["Todas"] + N.VIGENCIAS, key=key + "_vig")
        if v != "Todas":
            f["vigencia"] = v
    with c3:
        ar = st.selectbox("Área responsable", ["Todas"] + areas, key=key + "_area")
        if ar != "Todas":
            f["area"] = ar
    with c4:
        o = st.selectbox("Origen", ["Todos"] + N.ORIGENES, key=key + "_origen")
        if o != "Todos":
            f["origen"] = o
    return f


def _visor(doc_id: str, page: int):
    d = N.get_document(doc_id)
    if not d:
        st.warning("Documento no disponible.")
        return
    png = N.render_pdf_page(doc_id, page)
    if not png:
        st.warning("No fue posible renderizar la página.")
        return
    st.image(png, caption=f"{d['titulo']} · página {page} de {d['pages']}", width="stretch")


# --------------------------------------------------------------- biblioteca
def _tab_biblioteca():
    docs = N.list_documents()
    st.caption(f"{len(docs)} documento(s) en la biblioteca controlada. Los archivos viven en datos/normateca y no salen del equipo.")

    with st.expander("➕ Incorporar documento a la Normateca", expanded=not docs):
        up = st.file_uploader("PDF institucional (nativo o escaneado)", type=["pdf"], key="nt_up")
        c1, c2 = st.columns(2)
        with c1:
            titulo = st.text_input("Nombre del documento *", key="nt_titulo")
            tipo = st.selectbox("Tipo documental *", N.CATEGORIAS, key="nt_tipo")
            institucion = st.text_input("Institución emisora", value="DGCFT · SEP", key="nt_inst")
            version = st.text_input("Versión / revisión", key="nt_version")
            vigencia = st.selectbox("Vigencia", N.VIGENCIAS, key="nt_vig")
        with c2:
            fecha_emision = st.text_input("Fecha de emisión (AAAA-MM o AAAA-MM-DD)", key="nt_fem")
            fecha_publicacion = st.text_input("Fecha de publicación", key="nt_fpub")
            tema_doc = st.text_input("Tema", key="nt_tema")
            area = st.text_input("Área responsable", value="Control Escolar", key="nt_area")
            origen = st.selectbox("Origen del documento", N.ORIGENES, key="nt_origen")
        fuente = st.text_input("Fuente oficial (URL o referencia)", key="nt_fuente")
        sustituye = st.text_input("Sustituye a (documento o versión anterior)", key="nt_sustituye")
        notas = st.text_area("Notas de incorporación", key="nt_notas", height=70)
        if st.button("Procesar e incorporar", type="primary", key="nt_add"):
            if not up or not titulo.strip():
                st.error("Se requieren el archivo PDF y el nombre del documento.")
            else:
                meta = dict(titulo=titulo.strip(), tipo=tipo, institucion=institucion, fecha_emision=fecha_emision,
                            fecha_publicacion=fecha_publicacion, version=version, vigencia=vigencia, tema=tema_doc,
                            area=area, fuente=fuente, origen=origen, sustituye=sustituye, notas=notas,
                            oficial=1 if origen == "Normativa oficial" else 0)
                with st.spinner("Extrayendo texto, detectando escaneos y construyendo índices…"):
                    r = N.add_document(up.getvalue(), meta, up.name)
                if r.get("ok"):
                    st.success(f"Documento incorporado · {r['pages']} páginas · {r['chunks']} fragmentos"
                               + (f" · OCR en {r['ocr_pages']} página(s)" if r.get("ocr_pages") else ""))
                    st.rerun()
                elif r.get("duplicado"):
                    st.warning(f"Ya existe un documento idéntico (hash {r.get('hash','')[:12]}…). No se duplicó.")
                else:
                    st.error(r.get("error", "No se pudo incorporar el documento."))

    if not docs:
        st.info("La biblioteca está vacía. Puedes sembrar las normas oficiales de la DGCFT ya verificadas.")
        if st.button("Sembrar normas oficiales DGCFT", key="nt_seed"):
            n = N.sembrar_oficiales()
            st.success(f"{n} documento(s) incorporados.")
            st.rerun()
        return

    for d in docs:
        with st.container():
            st.markdown(
                f'<div class="nt-card"><h4>{html.escape(d["titulo"])}</h4>'
                f'<div class="nt-meta">{_chip(d.get("origen",""))}'
                f'{html.escape(d.get("tipo",""))} · {html.escape(d.get("institucion",""))} · '
                f'versión {html.escape(d.get("version") or "s/d")} · vigencia: {html.escape(d.get("vigencia",""))}<br>'
                f'{d.get("pages",0)} páginas · {d.get("chars",0):,} caracteres · '
                f'incorporado {html.escape((d.get("fecha_incorporacion") or "")[:10])}'
                + (f' · <b>OCR</b> en {d["ocr_pages"]} pág.' if d.get("ocr_pages") else "")
                + f'</div></div>', unsafe_allow_html=True)
            c1, c2, c3 = st.columns([1, 1, 2])
            with c1:
                if st.button("Abrir visor", key="nt_open_" + d["id"]):
                    st.session_state["nt_doc"] = d["id"]
                    st.session_state["nt_page"] = 1
            with c2:
                if st.button("Metadatos", key="nt_meta_" + d["id"]):
                    st.session_state["nt_meta_open"] = d["id"]
            with c3:
                st.caption(f"Fuente: {d.get('fuente') or 'no registrada'}")

            if st.session_state.get("nt_meta_open") == d["id"]:
                with st.form("nt_form_" + d["id"]):
                    nt = st.text_input("Título", value=d["titulo"])
                    nv = st.selectbox("Vigencia", N.VIGENCIAS, index=N.VIGENCIAS.index(d["vigencia"]) if d["vigencia"] in N.VIGENCIAS else 4)
                    no = st.selectbox("Origen", N.ORIGENES, index=N.ORIGENES.index(d["origen"]) if d["origen"] in N.ORIGENES else 0)
                    nn = st.text_area("Notas", value=d.get("notas") or "", height=60)
                    if st.form_submit_button("Guardar metadatos"):
                        N.update_metadata(d["id"], dict(titulo=nt, vigencia=nv, origen=no, notas=nn,
                                                        oficial=1 if no == "Normativa oficial" else 0))
                        st.success("Metadatos actualizados.")
                        st.rerun()
                if st.button("Eliminar de la biblioteca", key="nt_del_" + d["id"]):
                    N.delete_document(d["id"])
                    st.warning("Documento eliminado del índice (el original se conserva en datos/normateca).")
                    st.rerun()

    if st.session_state.get("nt_doc"):
        d = N.get_document(st.session_state["nt_doc"])
        if d:
            st.divider()
            st.markdown(f"#### Visor · {d['titulo']}")
            page = st.number_input("Página", 1, max(1, d["pages"]), value=int(st.session_state.get("nt_page", 1)), key="nt_page_num")
            _visor(d["id"], int(page))


# ----------------------------------------------------------------- buscador
def _tab_buscador():
    st.caption("Búsqueda híbrida: coincidencia textual (BM25) + similitud semántica local sobre los fragmentos indexados.")
    q = st.text_input("¿Qué deseas localizar?", placeholder="p. ej. registro de calificaciones, cancelación de diplomas…", key="nt_q")
    f = _filtros("nt_f")
    k = st.slider("Fragmentos a recuperar", 3, 15, 8, key="nt_k")
    if q.strip():
        hits = N.search(q, f, k=k)
        if not hits:
            st.warning("Sin coincidencias con los filtros actuales.")
            return
        st.caption(f"{len(hits)} fragmento(s) recuperados.")
        for h in hits:
            st.markdown(
                f'<div class="nt-card"><h4>{html.escape(h["documento"])}</h4>'
                f'<div class="nt-meta">{_chip(h.get("origen",""))}'
                f'pág. {h["page"]} · {html.escape(h.get("section") or "sin apartado")} · '
                f'versión {html.escape(h.get("version") or "s/d")} · vigencia: {html.escape(h.get("vigencia",""))} · '
                f'afinidad {h["score"]:.2f}</div>'
                f'<div class="nt-frag">{html.escape(h["text"][:700])}</div></div>', unsafe_allow_html=True)
            if st.button("Ver página en el visor", key="nt_see_" + str(h["chunk_id"])):
                st.session_state["nt_doc"] = h["doc_id"]
                st.session_state["nt_page"] = h["page"]
                st.rerun()
        if st.session_state.get("nt_doc"):
            d = N.get_document(st.session_state["nt_doc"])
            if d:
                st.divider()
                st.markdown(f"#### Visor · {d['titulo']}")
                page = st.number_input("Página", 1, max(1, d["pages"]),
                                       value=int(st.session_state.get("nt_page", 1)), key="nt_page_b")
                _visor(d["id"], int(page))


# ---------------------------------------------------------------- preguntas
def _tab_preguntas():
    st.caption("Respuestas con fundamento documental. Si no hay evidencia, ATRIO lo dice y no formula una conclusión normativa.")
    f = _filtros("nt_pf")
    p = st.text_area("Pregunta a la Normateca", placeholder="¿Qué procedimiento establece la DGCFT para el registro de calificaciones?",
                     key="nt_p", height=90)
    if st.button("Consultar", type="primary", key="nt_ask") and p.strip():
        with st.spinner("Recuperando evidencia…"):
            r = N.answer(p, f, k=5)
        N.registrar_consulta(p, r, "Normateca")
        st.markdown(f"**Confianza de la recuperación:** {r['confianza']}")
        st.markdown(r["answer"])
        if r.get("nota"):
            st.info(r["nota"])
        for s in r.get("sources", []):
            pag = s.get("page") or s.get("pagina") or 1
            with st.expander(f"{s['documento']} · pág. {pag}"):
                st.markdown(f"**Apartado:** {s.get('section') or s.get('apartado') or 'sin apartado'}")
                st.markdown(f"**Versión:** {s.get('version') or 's/d'} · **Vigencia:** {s.get('vigencia')}")
                st.markdown(f"**Origen:** {s.get('origen')}")
                st.markdown(f"**Fuente:** {s.get('fuente') or 'no registrada'}")
                if s.get("fragmento"):
                    st.markdown(f"> {s['fragmento'][:500]}")
                if s.get("doc_id") and st.button("Abrir página", key="nt_ps_" + str(s.get("chunk_id", pag))):
                    st.session_state["nt_doc"] = s["doc_id"]
                    st.session_state["nt_page"] = pag
                    st.rerun()

    st.divider()
    st.markdown("##### Consultas sugeridas")
    sugeridas = [
        "¿Cómo se registran las calificaciones?",
        "¿Qué documentos debe conservar el plantel?",
        "¿Cuál es el procedimiento de certificación?",
        "¿Qué pasa si se cancela un diploma?",
        "¿Qué responsabilidades tiene el director del plantel?",
    ]
    cols = st.columns(2)
    for i, s in enumerate(sugeridas):
        if cols[i % 2].button(s, key="nt_sug_" + str(i)):
            st.session_state["nt_p"] = s
            st.rerun()


# ----------------------------------------------------------------- historial
def _tab_historial():
    h = N.historial(60)
    if not h:
        st.info("Aún no hay consultas registradas.")
        return
    for r in h:
        with st.expander(f"{r['at'][:16].replace('T',' ')} · {r['question'][:90]}"):
            st.markdown(r["answer"])
            st.caption(f"Modo: {r.get('modo','')} · fuentes: {r.get('sources','')}")


# ------------------------------------------------------------------ alertas
def _tab_alertas():
    al = N.alertas()
    if not al:
        st.success("Sin alertas de vigencia ni metadatos incompletos.")
        return
    st.caption("Las alertas no concluyen por sí mismas que un documento esté vigente o derogado: señalan qué debe verificarse en la fuente oficial.")
    for x in al:
        st.markdown(f'<div class="nt-card"><h4>{html.escape(x.get("doc") or x.get("titulo") or "Documento")}</h4>'
                    f'<div class="nt-meta">{html.escape(x.get("tipo") or x.get("tipo_alerta") or "Alerta")} · '
                    f'{html.escape(x.get("detalle") or "")}</div></div>', unsafe_allow_html=True)


def panel():
    UI.heading("Normateca DGCFT", tema.PRESETS[tema.activo()]["accent"], tema.PRESETS[tema.activo()]["gold"])
    st.markdown(_css(), unsafe_allow_html=True)
    st.caption("Biblioteca documental institucional · normativa oficial, procedimientos internos y recomendaciones se mantienen separados.")
    N.init()
    t1, t2, t3, t4, t5 = st.tabs(["📚 Biblioteca", "🔎 Buscador", "💬 Preguntas", "🕘 Historial", "⚠️ Alertas"])
    with t1:
        _tab_biblioteca()
    with t2:
        _tab_buscador()
    with t3:
        _tab_preguntas()
    with t4:
        _tab_historial()
    with t5:
        _tab_alertas()
