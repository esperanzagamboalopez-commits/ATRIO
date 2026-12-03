# -*- coding: utf-8 -*-
from pathlib import Path
import json
import re
from docx import Document
from openpyxl import load_workbook
import fitz
import centro as C
import shutil
from datetime import datetime

def extraer_texto_docx(ruta):
    try:
        doc = Document(ruta)
        return chr(10).join([p.text for p in doc.paragraphs if p.text.strip()])
    except: return ""

def extraer_texto_excel(ruta):
    try:
        wb = load_workbook(ruta, read_only=True, data_only=True)
        texto = []
        for sheet in wb:
            for row in sheet.iter_rows(values_only=True):
                fila = [str(c) for c in row if c is not None]
                if fila: texto.append(" | ".join(fila))
        return chr(10).join(texto)
    except: return ""

def extraer_texto_pdf(ruta):
    try:
        doc = fitz.open(ruta)
        return chr(10).join([pag.get_text() for pag in doc])
    except: return ""

def _leer_memoria_segura(ruta):
    """Devuelve (diccionario, problema). No propaga errores de JSON o lectura."""
    if not ruta.is_file():
        return {}, "no_existe"
    try:
        contenido = ruta.read_text(encoding="utf-8-sig")
        if not contenido.strip():
            return {}, "vacio"
        datos = json.loads(contenido)
        if not isinstance(datos, dict):
            return {}, "estructura_invalida"
        return datos, None
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        return {}, type(exc).__name__


def indexar_carpeta(carpeta):
    ruta = Path(carpeta)
    if not ruta.exists() or not ruta.is_dir():
        return 0, 0

    base_conocimiento = {}
    archivos_leidos = 0
    for archivo in ruta.rglob("*"):
        if not archivo.is_file() or archivo.name.startswith("~$"):
            continue
        texto = ""
        try:
            sufijo = archivo.suffix.lower()
            if sufijo == ".docx":
                texto = extraer_texto_docx(archivo)
            elif sufijo in (".xlsx", ".xlsm"):
                texto = extraer_texto_excel(archivo)
            elif sufijo == ".pdf":
                texto = extraer_texto_pdf(archivo)
            elif sufijo in (".txt", ".json", ".py"):
                texto = archivo.read_text(encoding="utf-8-sig", errors="replace")
            if texto and len(texto) > 10:
                nombre_archivo = f"{archivo.parent.name} / {archivo.name}"
                base_conocimiento[nombre_archivo] = texto
                archivos_leidos += 1
        except (OSError, ValueError, RuntimeError):
            continue

    ruta_memoria = C.DATA / "memoria_carpetas.json"
    ruta_memoria.parent.mkdir(parents=True, exist_ok=True)
    memoria_actual, problema = _leer_memoria_segura(ruta_memoria)

    # Si el índice anterior está dañado, conservar una copia antes de regenerarlo.
    if problema and ruta_memoria.is_file() and problema not in ("vacio", "no_existe"):
        marca = datetime.now().strftime("%Y%m%d_%H%M%S")
        respaldo = ruta_memoria.with_name(f"memoria_carpetas.corrupta_{marca}.json")
        try:
            shutil.copy2(ruta_memoria, respaldo)
        except OSError:
            pass

    memoria_actual.update(base_conocimiento)
    temporal = ruta_memoria.with_name(ruta_memoria.name + ".tmp")
    try:
        temporal.write_text(
            json.dumps(memoria_actual, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporal.replace(ruta_memoria)
    finally:
        try:
            temporal.unlink(missing_ok=True)
        except OSError:
            pass
    return archivos_leidos, len(memoria_actual)



def buscar_en_memoria(pregunta):
    ruta = C.DATA / "memoria_carpetas.json"
    memoria, problema = _leer_memoria_segura(ruta)
    if problema or not memoria:
        return None

    stop = {"busca", "oficio", "carpeta", "documento", "pat", "memoria", "ejemplo", "dame", "para", "hacer", "el", "del", "los", "las", "que", "de"}
    palabras = [normal(p) for p in re.findall(r"[^\W\d_]{3,}", str(pregunta), flags=re.UNICODE)]
    palabras = [p for p in palabras if p and p not in stop]
    if not palabras:
        return None

    mejores = []
    for archivo, contenido in memoria.items():
        texto = str(contenido or "")
        contenido_norm = normal(texto)
        score = sum(1 for p in palabras if p in contenido_norm or p in normal(archivo))
        if score:
            mejores.append((score, str(archivo), texto))
    mejores.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if mejores:
        return f"Basado en tu archivo '{mejores[0][1]}':\n\n{mejores[0][2][:2000]}"
    return None

