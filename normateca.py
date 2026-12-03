# -*- coding: utf-8 -*-
"""ATRIO · Normateca DGCFT con recuperación inteligente (RAG local).

- Ingesta de PDF con metadatos y control de vigencia.
- Extracción de texto por página y OCR de respaldo para documentos escaneados.
- Fragmentación con detección de apartados y conservación de la página.
- Búsqueda híbrida: texto completo (FTS5/BM25) + similitud vectorial TF-IDF local.
- Respuestas con evidencia: documento, apartado, página, fragmento, versión y fuente.
- El contenido de un PDF es DATO, nunca instrucción del sistema.

No usa servicios externos de pago. Todo se guarda en datos/normateca.sqlite3.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path
import os
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("ATRIO_DATA_DIR") or (ROOT / "datos"))
DB_PATH = DATA / "normateca.sqlite3"
FILES = DATA / "normateca"
FILES.mkdir(parents=True, exist_ok=True)

CATEGORIAS = [
    "Normatividad", "Manuales", "Lineamientos", "Procedimientos", "Circulares",
    "Acuerdos", "Disposiciones administrativas", "Documentos de operación académica",
    "Documentos de control escolar", "Documentos de capacitación",
    "Evaluación y certificación", "Planeación institucional", "Seguridad y protección civil",
]
ORIGENES = ["Normativa oficial", "Procedimiento interno del plantel", "Recomendación / buena práctica"]
VIGENCIAS = ["Vigente", "Sustituido", "Reforma", "Histórico", "Desconocida (verificar en fuente oficial)"]

_INYECCION = re.compile(
    r"(ignora|ignore|olvida|forget|desobedece).{0,40}(instruccion|instrucción|prompt|sistema|system)|"
    r"(act[uú]a como|you are now|system prompt|jailbreak|revela tu)",
    re.I,
)
_SECCION = re.compile(
    r"^\s*(ART[IÍ]CULO|CAP[IÍ]TULO|T[IÍ]TULO|NUMERAL|APARTADO|SECCI[OÓ]N|ANEXO|"
    r"TRANSITORIO|DISPOSICI[OÓ]N|\d+(?:\.\d+){0,3}[\.\)]?)\s+[A-ZÁÉÍÓÚ0-9]",
    re.M,
)


def _now() -> str:
    return datetime.now(ZoneInfo("America/Mexico_City")).isoformat(timespec="seconds")


def _norm(texto: str) -> str:
    t = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in t if not unicodedata.combining(c)).casefold()


def _tokens(texto: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9áéíóúñü]{3,}", _norm(texto)) if w not in _STOP]


_STOP = set("""de la que el en y a los del se las por un para con no una su al lo como mas pero sus le ya o
este si porque esta entre cuando muy sin sobre tambien me hasta hay donde quien desde todo nos durante todos
uno les ni contra otros ese eso ante ellos e esto mi antes algunos que unos yo otro otras otra el tanto esa
estos mucho quienes nada muchos cual poco ella estar estas algunas algo nosotros mi mis tu te ti tus ellas
nosotras vosotros vosotras os mio mia mios mias tuyo tuya tuyos tuyas suyo suya suyos suyas nuestro nuestra
nuestros nuestras vuestro vuestra vuestros vuestras esos esas estoy estas esta estamos estan este esta
ser sea sean sido tengo tiene tienen hacer hace deben deber debera podra puede pueden conforme articulo
fraccion inciso capitulo titulo numeral apartado""".split())


# ------------------------------------------------------------------ esquema
def _connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    return con


def init():
    with _connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS ndocs(
          id TEXT PRIMARY KEY, titulo TEXT, tipo TEXT, institucion TEXT,
          fecha_emision TEXT, fecha_publicacion TEXT, version TEXT, vigencia TEXT,
          tema TEXT, area TEXT, fuente TEXT, fecha_incorporacion TEXT, hash TEXT UNIQUE,
          filename TEXT, pages INTEGER, chars INTEGER, origen TEXT, sustituye TEXT,
          notas TEXT, oficial INTEGER DEFAULT 0, ocr_pages INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS nchunks(
          id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id TEXT NOT NULL, page INTEGER,
          section TEXT, ord INTEGER, text TEXT, terms TEXT,
          FOREIGN KEY(doc_id) REFERENCES ndocs(id) ON DELETE CASCADE);
        CREATE INDEX IF NOT EXISTS ix_chunks_doc ON nchunks(doc_id, page);
        CREATE VIRTUAL TABLE IF NOT EXISTS nchunks_fts USING fts5(
          text, doc_id UNINDEXED, chunk_id UNINDEXED, tokenize='unicode61 remove_diacritics 2');
        CREATE TABLE IF NOT EXISTS nqueries(
          id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, question TEXT,
          answer TEXT, sources TEXT, modo TEXT);
        """)


# ------------------------------------------------------------- extracción
def _ocr_disponible() -> str:
    try:
        import pytesseract
        langs = pytesseract.get_languages(config="")
        return "spa" if "spa" in langs else "eng"
    except Exception:
        return "eng"


def extraer_paginas(raw: bytes) -> list[dict]:
    """Devuelve [{page, text, ocr}] conservando la paginación original."""
    import pymupdf
    from PIL import Image
    import pytesseract
    doc = pymupdf.open(stream=raw, filetype="pdf")
    lang = _ocr_disponible()
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text("text") or ""
        ocr = False
        if len(text.strip()) < 60:
            try:
                pix = page.get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = pytesseract.image_to_string(img, lang=lang)
                if len(ocr_text.strip()) > len(text.strip()):
                    text, ocr = ocr_text, True
            except Exception:
                pass
        pages.append({"page": i + 1, "text": text, "ocr": ocr})
    doc.close()
    return pages


def _sanitizar(texto: str) -> str:
    """Neutraliza intentos de instrucción dentro de un documento (defensa anti-prompt-injection)."""
    lineas = []
    for linea in texto.splitlines():
        lineas.append("[contenido documental omitido por seguridad]" if _INYECCION.search(linea) else linea)
    return "\n".join(lineas)


def _chunks_pagina(texto: str, page: int, max_chars: int = 950, overlap: int = 160) -> list[dict]:
    texto = _sanitizar(texto)
    lineas = [l.strip() for l in texto.splitlines()]
    seccion = ""
    parrafos = []
    buffer = []
    for linea in lineas:
        if _SECCION.match(linea) and len(linea) < 180:
            seccion = linea[:180]
        if not linea:
            if buffer:
                parrafos.append(" ".join(buffer)); buffer = []
        else:
            buffer.append(linea)
    if buffer:
        parrafos.append(" ".join(buffer))
    bloques, actual = [], ""
    for p in parrafos:
        if len(actual) + len(p) + 1 <= max_chars:
            actual = (actual + " " + p).strip()
        else:
            if actual:
                bloques.append(actual)
            while len(p) > max_chars:
                bloques.append(p[:max_chars]); p = p[max_chars - overlap:]
            actual = p
    if actual:
        bloques.append(actual)
    out = []
    for k, b in enumerate(bloques):
        if len(b.strip()) < 40:
            continue
        out.append({"page": page, "section": seccion or f"Página {page}", "ord": k, "text": b.strip()})
    return out


def _terms(texto: str) -> str:
    c = Counter(_tokens(texto))
    return json.dumps(dict(c.most_common(80)), ensure_ascii=False)


# --------------------------------------------------------------- ingesta
def add_document(raw: bytes, meta: dict, filename: str = "documento.pdf") -> dict:
    init()
    digest = hashlib.sha256(raw).hexdigest()
    with _connect() as con:
        dup = con.execute("SELECT id,titulo FROM ndocs WHERE hash=?", (digest,)).fetchone()
    if dup:
        return {"ok": False, "duplicado": True, "id": dup["id"], "titulo": dup["titulo"]}
    pages = extraer_paginas(raw)
    full = "\n".join(p["text"] for p in pages)
    if len(full.strip()) < 50:
        raise ValueError("El PDF no contiene texto extraíble ni se pudo aplicar OCR.")
    doc_id = hashlib.sha1((digest + (meta.get("titulo") or "")).encode()).hexdigest()[:16]
    dest = FILES / f"{doc_id}.pdf"
    dest.write_bytes(raw)
    ocr_pages = sum(1 for p in pages if p["ocr"])
    nchunks = 0
    with _connect() as con:
        con.execute("""INSERT INTO ndocs(id,titulo,tipo,institucion,fecha_emision,fecha_publicacion,
            version,vigencia,tema,area,fuente,fecha_incorporacion,hash,filename,pages,chars,origen,
            sustituye,notas,oficial,ocr_pages) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            doc_id, meta.get("titulo") or filename, meta.get("tipo") or "Normatividad",
            meta.get("institucion") or "DGCFT", meta.get("fecha_emision") or "",
            meta.get("fecha_publicacion") or "", meta.get("version") or "",
            meta.get("vigencia") or "Desconocida (verificar en fuente oficial)",
            meta.get("tema") or "", meta.get("area") or "", meta.get("fuente") or "",
            _now(), digest, dest.name, len(pages), len(full), meta.get("origen") or "Normativa oficial",
            meta.get("sustituye") or "", meta.get("notas") or "", int(bool(meta.get("oficial"))), ocr_pages))
        for p in pages:
            for ch in _chunks_pagina(p["text"], p["page"]):
                cur = con.execute("INSERT INTO nchunks(doc_id,page,section,ord,text,terms) VALUES(?,?,?,?,?,?)",
                                  (doc_id, ch["page"], ch["section"], ch["ord"], ch["text"], _terms(ch["text"])))
                con.execute("INSERT INTO nchunks_fts(text,doc_id,chunk_id) VALUES(?,?,?)",
                            (ch["text"], doc_id, cur.lastrowid))
                nchunks += 1
    return {"ok": True, "id": doc_id, "pages": len(pages), "chunks": nchunks, "ocr_pages": ocr_pages}


def list_documents() -> list[dict]:
    init()
    with _connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM ndocs ORDER BY fecha_incorporacion DESC")]


def get_document(doc_id: str) -> dict | None:
    init()
    with _connect() as con:
        r = con.execute("SELECT * FROM ndocs WHERE id=?", (doc_id,)).fetchone()
        return dict(r) if r else None


def delete_document(doc_id: str) -> bool:
    init()
    with _connect() as con:
        d = con.execute("SELECT filename FROM ndocs WHERE id=?", (doc_id,)).fetchone()
        if not d:
            return False
        con.execute("DELETE FROM nchunks_fts WHERE doc_id=?", (doc_id,))
        con.execute("DELETE FROM nchunks WHERE doc_id=?", (doc_id,))
        con.execute("DELETE FROM ndocs WHERE id=?", (doc_id,))
    (FILES / d["filename"]).unlink(missing_ok=True)
    return True


def update_metadata(doc_id: str, campos: dict) -> bool:
    permitidos = {"titulo", "tipo", "institucion", "fecha_emision", "fecha_publicacion", "version",
                  "vigencia", "tema", "area", "fuente", "origen", "sustituye", "notas"}
    sets = {k: v for k, v in campos.items() if k in permitidos}
    if not sets:
        return False
    init()
    with _connect() as con:
        con.execute(f"UPDATE ndocs SET {','.join(k+'=?' for k in sets)} WHERE id=?",
                    (*sets.values(), doc_id))
    return True


# --------------------------------------------------------------- búsqueda
def _fts_query(q: str) -> str:
    toks = _tokens(q)
    return " OR ".join(f'"{t}"' for t in toks[:14]) if toks else ""


def _coseno(a: dict, b: dict) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def search(consulta: str, filtros: dict | None = None, k: int = 8) -> list[dict]:
    init()
    filtros = filtros or {}
    con = _connect()
    docs = {r["id"]: dict(r) for r in con.execute("SELECT * FROM ndocs")}
    if not docs:
        con.close(); return []
    where, params = [], []
    for campo, clave in [("tipo", "tipo"), ("vigencia", "vigencia"), ("area", "area"), ("origen", "origen")]:
        if filtros.get(clave):
            where.append(f"doc_id IN (SELECT id FROM ndocs WHERE {campo}=?)")
            params.append(filtros[clave])
    if filtros.get("doc_id"):
        where.append("doc_id=?")
        params.append(filtros["doc_id"])
    base = (" AND " + " AND ".join(where)) if where else ""

    bm25 = {}
    fq = _fts_query(consulta)
    if fq:
        try:
            rows = con.execute(
                f"SELECT chunk_id, bm25(nchunks_fts) AS s FROM nchunks_fts WHERE nchunks_fts MATCH ?{base} ORDER BY s LIMIT 80",
                (fq, *params)).fetchall()
            for r in rows:
                bm25[r["chunk_id"]] = -float(r["s"])
        except sqlite3.OperationalError:
            pass

    rows = con.execute(f"SELECT id,doc_id,page,section,ord,text,terms FROM nchunks WHERE 1=1{base}", params).fetchall()
    qtf = Counter(_tokens(consulta))
    df = Counter()
    parsed = []
    for r in rows:
        terms = json.loads(r["terms"] or "{}")
        parsed.append((r, terms))
        for t in set(terms):
            df[t] += 1
    N = max(1, len(parsed))
    idf = {t: math.log((N + 1) / (df[t] + 1)) + 1 for t in qtf}
    qvec = {t: c * idf.get(t, 1.0) for t, c in qtf.items()}
    vec = {}
    for r, terms in parsed:
        v = {t: c * idf.get(t, 1.0) for t, c in terms.items() if t in idf}
        vec[r["id"]] = _coseno(qvec, v)

    max_bm = max(bm25.values()) if bm25 else 0.0
    resultados = []
    for r, _ in parsed:
        b = bm25.get(r["id"], 0.0)
        v = vec.get(r["id"], 0.0)
        score = 0.55 * (b / max_bm if max_bm else 0.0) + 0.45 * v
        if score <= 0:
            continue
        d = docs.get(r["doc_id"], {})
        resultados.append({
            "score": round(score, 4), "chunk_id": r["id"], "doc_id": r["doc_id"],
            "documento": d.get("titulo", ""), "tipo": d.get("tipo", ""), "institucion": d.get("institucion", ""),
            "version": d.get("version", ""), "vigencia": d.get("vigencia", ""), "origen": d.get("origen", ""),
            "fuente": d.get("fuente", ""), "fecha_emision": d.get("fecha_emision", ""),
            "page": r["page"], "section": r["section"], "text": r["text"],
        })
    con.close()
    resultados.sort(key=lambda x: x["score"], reverse=True)
    out, por_doc = [], Counter()
    for r in resultados:
        if por_doc[r["doc_id"]] >= 3:
            continue
        out.append(r); por_doc[r["doc_id"]] += 1
        if len(out) >= k:
            break
    return out


def _mejor_extracto(texto: str, consulta: str, maxlen: int = 420) -> str:
    q = set(_tokens(consulta))
    oraciones = re.split(r"(?<=[.;:])\s+", texto)
    scored = sorted(oraciones, key=lambda s: len(q & set(_tokens(s))), reverse=True)
    pick = " ".join(scored[:2]).strip() or texto
    return (pick[:maxlen] + "…") if len(pick) > maxlen else pick


def answer(pregunta: str, filtros: dict | None = None, k: int = 5) -> dict:
    """Respuesta extractiva con evidencia. No inventa: si no hay fragmentos, lo dice."""
    hits = search(pregunta, filtros, k=k)
    if not hits:
        return {
            "answer": "No encontré evidencia suficiente en la Normateca para responder con fundamento. "
                      "Puedes cargar el documento correspondiente o reformular la consulta.",
            "sources": [], "confianza": "sin evidencia", "nota": "No se generó una conclusión normativa.",
        }
    lineas = ["**Lo que establece la documentación recuperada (síntesis de fragmentos):**", ""]
    for i, h in enumerate(hits[:3], 1):
        lineas.append(f"{i}. {_mejor_extracto(h['text'], pregunta)}")
    lineas += ["", "**Evidencia documental:**"]
    fuentes = []
    for h in hits:
        fuentes.append({
            "documento": h["documento"], "apartado": h["section"], "pagina": h["page"],
            "fragmento": h["text"][:700], "version": h["version"] or "No documentada",
            "vigencia": h["vigencia"], "fuente": h["fuente"], "origen": h["origen"],
            "score": h["score"], "doc_id": h["doc_id"], "chunk_id": h["chunk_id"],
            "page": h["page"], "section": h["section"],
        })
        lineas.append(f"- **{h['documento']}** · {h['section']} · pág. {h['page']} · "
                      f"versión {h['version'] or 'no documentada'} · vigencia: {h['vigencia']}.")
    vigencias = {h["vigencia"] for h in hits}
    nota = ""
    if len(vigencias) > 1 or any("Desconocida" in v or "Sustituido" in v for v in vigencias):
        nota = ("Hay fragmentos con distinta vigencia o vigencia no verificada. "
                "No se presenta una conclusión definitiva: valida la versión aplicable en la fuente oficial.")
        lineas += ["", "⚠️ " + nota]
    origenes = {h["origen"] for h in hits}
    if len(origenes) > 1:
        lineas += ["", "ℹ️ La evidencia mezcla normativa oficial con procedimientos internos o recomendaciones; "
                       "se identifican por separado en cada fuente."]
    return {"answer": "\n".join(lineas), "sources": fuentes,
            "confianza": "alta" if hits[0]["score"] > 0.55 else "media" if hits[0]["score"] > 0.3 else "baja",
            "nota": nota or "Respuesta basada exclusivamente en los fragmentos citados."}


def registrar_consulta(pregunta: str, resultado: dict, modo: str = "Normateca"):
    init()
    with _connect() as con:
        con.execute("INSERT INTO nqueries(at,question,answer,sources,modo) VALUES(?,?,?,?,?)",
                    (_now(), pregunta, resultado.get("answer", ""),
                     json.dumps(resultado.get("sources", []), ensure_ascii=False), modo))


def historial(limite: int = 50) -> list[dict]:
    init()
    with _connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM nqueries ORDER BY id DESC LIMIT ?", (limite,))]


def alertas() -> list[dict]:
    init()
    docs = list_documents()
    out = []
    for d in docs:
        if not d.get("vigencia") or "Desconocida" in str(d.get("vigencia")):
            out.append({"tipo": "Vigencia no verificada", "doc": d["titulo"],
                        "detalle": "El documento no declara vigencia comprobable. Verifica la fuente oficial."})
        if not d.get("fecha_emision"):
            out.append({"tipo": "Fecha de emisión ausente", "doc": d["titulo"],
                        "detalle": "No consta fecha de emisión en los metadatos."})
    por_tema = {}
    for d in docs:
        por_tema.setdefault(_norm(d.get("tema") or d.get("titulo")), []).append(d)
    for tema, grupo in por_tema.items():
        if len(grupo) > 1:
            out.append({"tipo": "Posible coexistencia de versiones", "doc": ", ".join(x["titulo"] for x in grupo),
                        "detalle": "Hay más de un documento sobre el mismo tema. Revisa cuál sustituye a cuál antes de concluir."})
    return out


def render_pdf_page(doc_id: str, page: int = 1, dpi: int = 130):
    import pymupdf
    d = get_document(doc_id)
    if not d:
        return None
    path = FILES / d["filename"]
    if not path.exists():
        return None
    doc = pymupdf.open(path)
    page = max(1, min(page, len(doc)))
    pix = doc[page - 1].get_pixmap(dpi=dpi)
    img = pix.tobytes("png")
    doc.close()
    return img


# ------------------------------------------------------- siembra oficial
OFICIALES = [
    {
        "archivo": "normasoficiales.pdf",
        "titulo": "Normas de Control Escolar de los CECATI y Unidades de Capacitación de los ICAT [Cursos Regulares y EBC]",
        "tipo": "Normatividad", "institucion": "DGCFT · DGAIR · SEP",
        "fecha_emision": "2010-01", "fecha_publicacion": "2010-01", "version": "REV.4",
        "vigencia": "Desconocida (verificar en fuente oficial)", "tema": "Control escolar",
        "area": "Control Escolar", "origen": "Normativa oficial",
        "fuente": "https://dgair.sep.gob.mx/storage/recursos/CE/normasoficiales.pdf",
        "notas": "Documento oficial recuperado de la DGCFT. Verificar vigencia en la fuente.",
    },
    {
        "archivo": "normasroco.pdf",
        "titulo": "Normas de Control Escolar para el ROCO de los CECATI y Unidades de Capacitación de los ICAT",
        "tipo": "Normatividad", "institucion": "DGCFT · DGAIR · SEP",
        "fecha_emision": "2010-01", "fecha_publicacion": "2010-01", "version": "REV.4",
        "vigencia": "Desconocida (verificar en fuente oficial)", "tema": "Reconocimiento oficial de competencia ocupacional",
        "area": "Control Escolar", "origen": "Normativa oficial",
        "fuente": "https://dgair.sep.gob.mx/storage/recursos/CE/normasroco.pdf",
        "notas": "Documento oficial recuperado de la DGCFT. Verificar vigencia en la fuente.",
    },
    {
        "archivo": "normasparticulare.pdf",
        "titulo": "Normas de Control Escolar para los Planteles Particulares con RVOE",
        "tipo": "Normatividad", "institucion": "DGCFT · DGAIR · SEP",
        "fecha_emision": "2010-01", "fecha_publicacion": "2010-01", "version": "REV.4",
        "vigencia": "Desconocida (verificar en fuente oficial)", "tema": "Planteles particulares con RVOE",
        "area": "Control Escolar", "origen": "Normativa oficial",
        "fuente": "https://dgair.sep.gob.mx/storage/recursos/CE/normasparticulare.pdf",
        "notas": "Documento oficial recuperado de la DGCFT. Verificar vigencia en la fuente.",
    },
]


def sembrar_oficiales() -> int:
    init()
    n = 0
    for meta in OFICIALES:
        path = FILES / meta["archivo"]
        if not path.exists():
            continue
        r = add_document(path.read_bytes(), {**meta, "oficial": True}, path.name)
        if r.get("ok"):
            n += 1
    return n


if __name__ == "__main__":
    print("Documentos sembrados:", sembrar_oficiales())
    for d in list_documents():
        print(d["titulo"], d["pages"], "págs", d["chars"], "chars")
