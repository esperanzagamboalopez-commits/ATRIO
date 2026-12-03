# -*- coding: utf-8 -*-
"""Reparación conservadora de la capa del Asistente Virtual de ATRIO.

Ejecutar desde la carpeta raíz de ATRIO, junto a los tres módulos objetivo.
No modifica centro.py, app.py, SISAE.zip, la base SQLite ni los documentos.
"""
from __future__ import annotations

import argparse
import ast
import os
from datetime import datetime
from pathlib import Path
import shutil
import sys
import tempfile

TARGETS = (
    "asistente_atrio_101214.py",
    "atrio_consultas_1012141.py",
    "indexador_conocimiento.py",
)


def read_source(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252")


def function_span(source: str, function_name: str) -> tuple[int, int]:
    tree = ast.parse(source)
    node = next(
        (n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == function_name),
        None,
    )
    if node is None:
        raise RuntimeError(f"No se encontró la función {function_name}().")
    lines = source.splitlines(keepends=True)
    start = sum(len(line) for line in lines[: node.lineno - 1])
    end = sum(len(line) for line in lines[: node.end_lineno])
    return start, end


def replace_function(source: str, function_name: str, replacement: str) -> str:
    start, end = function_span(source, function_name)
    replacement = replacement.rstrip() + "\n\n"
    return source[:start] + replacement + source[end:]


def add_import(source: str, import_line: str) -> str:
    if import_line in source:
        return source
    lines = source.splitlines(keepends=True)
    # Insert after the existing import block (simple top-level imports only).
    last_import = -1
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(("import ", "from ")):
            last_import = i
        elif stripped and not stripped.startswith(("#", '"""', "'''")) and last_import >= 0:
            break
    if last_import < 0:
        return import_line + "\n" + source
    lines.insert(last_import + 1, import_line + "\n")
    return "".join(lines)


def patch_consultas(source: str) -> str:
    source = replace_function(source, "buscar_en_oferta_pdf", r'''def buscar_en_oferta_pdf(pregunta):
    """Busca coincidencias en el TXT de oferta, usando la carpeta de recursos de ATRIO."""
    ruta = Path(C.RES) / "OFERTA_EDUCATIVA.txt"
    if not ruta.is_file():
        return "El archivo de Oferta Educativa no está cargado en datos/recursos."
    try:
        texto = ruta.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        return f"No pude leer el archivo de Oferta Educativa ({type(exc).__name__})."

    palabras = [
        normal(p) for p in re.findall(r"[^\W\d_]{3,}", str(pregunta), flags=re.UNICODE)
    ]
    stop = {"cuanto", "cuesta", "precio", "curso", "costo", "oferta", "educativa", "por", "favor", "que", "vale"}
    palabras = [p for p in palabras if p not in stop]
    if not palabras:
        return "Dime el nombre del curso y buscaré su precio."

    lineas = texto.splitlines()
    evaluadas = []
    for i, linea in enumerate(lineas):
        linea_norm = normal(linea)
        score = sum(1 for palabra in palabras if palabra in linea_norm)
        if score:
            evaluadas.append((score, i))
    if not evaluadas:
        return f"No encontré coincidencias para: {' '.join(palabras)}."

    evaluadas.sort(key=lambda item: (item[0], -item[1]), reverse=True)
    fragments = []
    usadas = set()
    for _, pos in evaluadas[:3]:
        inicio, fin = max(0, pos - 2), min(len(lineas), pos + 5)
        clave = (inicio, fin)
        if clave not in usadas:
            usadas.add(clave)
            fragments.append("\n".join(lineas[inicio:fin]))
    return "Encontré estas coincidencias en la Oferta Educativa:\n\n" + "\n\n---\n\n".join(fragments)''')

    source = replace_function(source, "buscar_memoria", r'''def buscar_memoria(pregunta):
    """Busca documentos históricos. JSON ausente, vacío o inválido no debe derribar el chat."""
    ruta = Path(C.DATA) / "memoria_carpetas.json"
    if not ruta.is_file():
        return "La memoria de carpetas está vacía. Ve a Ajustes y escanea la carpeta documental."
    try:
        texto_json = ruta.read_text(encoding="utf-8-sig")
        if not texto_json.strip():
            return "La memoria está vacía (el archivo no tiene contenido)."
        memoria = json.loads(texto_json)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        return f"No pude leer memoria_carpetas.json ({type(exc).__name__}). Vuelve a escanear desde Ajustes."

    if not isinstance(memoria, dict):
        return "La memoria existe, pero su estructura no es un catálogo de documentos. Vuelve a escanear desde Ajustes."

    stop = {"busca", "oficio", "carpeta", "documento", "pat", "memoria", "ejemplo", "dame", "para", "hacer", "el", "del", "los", "las", "que", "de"}
    palabras = [normal(p) for p in re.findall(r"[^\W\d_]{3,}", str(pregunta), flags=re.UNICODE)]
    palabras = [p for p in palabras if p and p not in stop]
    if not palabras:
        return "Dime qué palabra clave busco en tus carpetas (por ejemplo: SISAE, PAT u oficio)."

    mejores = []
    for archivo, contenido in memoria.items():
        texto = str(contenido or "")
        contenido_norm = normal(texto)
        score = sum(1 for palabra in palabras if palabra in contenido_norm or palabra in normal(archivo))
        if score:
            mejores.append((score, str(archivo), texto))
    mejores.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if mejores:
        return f"Basado en tu archivo '{mejores[0][1]}':\n\n{mejores[0][2][:2000]}"
    return "Revisé la memoria, pero no encontré un documento que coincida."''')

    # Contrato uniforme para el enrutador del asistente: (texto, fuente, estado).
    if "def responder(" not in source:
        source += r'''


def responder(pregunta, C, grupos=None):
    """Enrutador local. Siempre devuelve (respuesta, fuente, estado) o None."""
    q = normal(pregunta)
    if any(k in q for k in ("cuesta", "precio", "costo", "vale", "oferta", "soldadura", "electricidad", "informatica")):
        return (buscar_en_oferta_pdf(pregunta), "Oferta Educativa · OFERTA_EDUCATIVA.txt", {})
    if any(k in q for k in ("alumno", "estudiante", "control", "discapacidad", "matricula", "inscrito", "alan", "baruch")):
        return (consultar_alumnos_sisae(pregunta), "SISAE · INSCRIPCION.DBF", {})
    if any(k in q for k in ("oficio", "carpeta", "documento", "pat", "subdireccion", "memoria", "ejemplo", "sisae")):
        return (buscar_memoria(pregunta), "Centro de Conocimiento · memoria_carpetas.json", {})
    return None
'''
    return source


def patch_indexador(source: str) -> str:
    source = add_import(source, "import shutil")
    source = add_import(source, "from datetime import datetime")

    helper = r'''def _leer_memoria_segura(ruta):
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


'''
    if "def _leer_memoria_segura(" not in source:
        start, _ = function_span(source, "indexar_carpeta")
        source = source[:start] + helper + source[start:]

    source = replace_function(source, "indexar_carpeta", r'''def indexar_carpeta(carpeta):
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
    return archivos_leidos, len(memoria_actual)''')

    source = replace_function(source, "buscar_en_memoria", r'''def buscar_en_memoria(pregunta):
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
    return None''')
    return source


def patch_asistente(source: str) -> str:
    helper = r'''def _respuesta_3(valores, fuente="Consulta local ATRIO", estado=None):
    """Normaliza retornos antiguos de 1/2 elementos al contrato de 3 elementos."""
    if valores is None:
        return None
    if isinstance(valores, (tuple, list)):
        if len(valores) == 3:
            texto, origen, contexto = valores
            return str(texto or ""), str(origen or fuente), contexto if isinstance(contexto, dict) else {}
        if len(valores) == 2:
            texto, origen = valores
            return str(texto or ""), str(origen or fuente), dict(estado or {})
        if len(valores) == 1:
            return str(valores[0] or ""), fuente, dict(estado or {})
        raise ValueError(f"Respuesta del asistente con {len(valores)} elementos; se esperaban 1, 2 o 3.")
    return str(valores), fuente, dict(estado or {})'''
    try:
        function_span(source, "_respuesta_3")
        source = replace_function(source, "_respuesta_3", helper)
    except RuntimeError:
        start, _ = function_span(source, "consulta_local")
        source = source[:start] + helper + "\n\n\n" + source[start:]

    source = replace_function(source, "consulta_local", r'''def consulta_local(pregunta, grupos, C, hoy=None):
    """Consulta el enrutador local y normaliza todas las respuestas a tres campos."""
    try:
        import atrio_consultas_1012141 as REG
        respuesta = REG.responder(pregunta, C, grupos)
        if respuesta is not None:
            return _respuesta_3(respuesta, "Consultas locales ATRIO")
    except Exception as exc:
        print(f"[ATRIO Asistente] Falló REG.responder: {type(exc).__name__}: {exc}")

    basica = consulta_local_basica(pregunta, grupos, C, hoy)
    return _respuesta_3(basica, "Guía local ATRIO") if basica is not None else None''')

    # El fallback de consulta_local ahora ya devuelve tres elementos.
    source = source.replace(
        "        old=consulta_local(pregunta,groups,C)\n        if old: return old[0],old[1],{}",
        "        old=consulta_local(pregunta,groups,C)\n        if old: return _respuesta_3(old, \"Consulta local ATRIO\")",
    )

    source = replace_function(source, "responder_con_normateca", r'''def responder_con_normateca(pregunta, C, contexto=None):
    """Enruta primero fuentes explícitas y conserva siempre (respuesta, fuente, estado)."""
    estado = dict(contexto or {})
    if _es_saludo(pregunta):
        return (
            "¡Hola! Soy el Asistente de ATRIO, de la Jefatura de Capacitación del CECATI 31. "
            "Puedo revisar programación, oferta educativa, inscripciones SISAE, PEA, pendientes y documentos históricos. "
            "¿Qué necesitas revisar hoy?",
            "Asistente ATRIO · conversación",
            estado,
        )

    t = normalizar(pregunta)
    if any(x in t for x in _IDENTIDAD):
        return (
            "Soy el Asistente de ATRIO. Consulto fuentes locales disponibles: programación, SISAE, PEA, "
            "oferta educativa y documentos indexados. Indico cuando un dato no se puede verificar.",
            "Asistente ATRIO · identidad",
            estado,
        )

    if _pide_normativa(pregunta):
        try:
            import normateca as N
            r = N.answer(pregunta, {}, k=5)
            N.registrar_consulta(pregunta, r, "Asistente virtual · Normateca")
            extra = "\n\n" + r["nota"] if r.get("nota") else ""
            return r["answer"] + extra, "Normateca DGCFT · evidencia documental", dict(estado, normateca=True)
        except Exception as exc:
            print(f"[ATRIO Asistente] Normateca: {type(exc).__name__}: {exc}")
            return (
                f"No pude consultar la Normateca en este momento ({type(exc).__name__}). "
                "Puedes abrir el módulo Normateca DGCFT para revisar la biblioteca directamente.",
                "Normateca DGCFT · no disponible",
                estado,
            )

    # Las fuentes concretas tienen prioridad sobre la búsqueda histórica genérica.
    try:
        import atrio_consultas_1012141 as REG
        directa = REG.responder(pregunta, C, None)
        if directa is not None:
            return _respuesta_3(directa, "Consultas locales ATRIO", estado)
    except Exception as exc:
        print(f"[ATRIO Asistente] Fuentes locales: {type(exc).__name__}: {exc}")

    # Búsqueda histórica secundaria: el retorno se normaliza a tres elementos.
    try:
        import indexador_conocimiento as IDX
        contexto_historico = IDX.buscar_en_memoria(pregunta)
    except Exception as exc:
        print(f"[ATRIO Asistente] Índice documental: {type(exc).__name__}: {exc}")
        contexto_historico = None
    if contexto_historico:
        return (
            "Encontré información relevante en tus documentos del ciclo escolar:\n\n"
            + str(contexto_historico)
            + "\n\n¿Quieres que use este formato como referencia para preparar un nuevo documento?",
            "Centro de Conocimiento Histórico",
            dict(estado, historico=True),
        )

    return _respuesta_3(responder_local(pregunta, C, estado), "Asistente local ATRIO", estado)''')

    # Captura final de seguridad: evita que una excepción inesperada cierre el chat.
    source = source.replace(
        "        except (sqlite3.Error,OSError,ValueError,KeyError) as exc:\n            answer=\"No pude verificar la fuente local (\"+type(exc).__name__+\"). Ejecuta la comprobación del paquete para revisar la instalación.\"\n            source,state=\"Diagnóstico de lectura\",{}",
        "        except Exception as exc:\n            print(f\"[ATRIO Asistente] Error de consulta: {type(exc).__name__}: {exc}\")\n            answer=\"No pude completar la consulta local (\"+type(exc).__name__+\"). Revisa el mensaje técnico en la consola de ATRIO.\"\n            source,state=\"Diagnóstico del Asistente\",{}",
    )
    return source


def main() -> int:
    parser = argparse.ArgumentParser(description="Repara únicamente los tres módulos del Asistente Virtual de ATRIO.")
    parser.add_argument("--dry-run", action="store_true", help="Valida los cambios sin escribir archivos.")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    paths = {name: root / name for name in TARGETS}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        print("ERROR: faltan archivos requeridos; no se modificó nada:")
        for item in missing:
            print(" -", item)
        return 2

    originals = {name: read_source(path) for name, path in paths.items()}
    try:
        patched = {
            "atrio_consultas_1012141.py": patch_consultas(originals["atrio_consultas_1012141.py"]),
            "indexador_conocimiento.py": patch_indexador(originals["indexador_conocimiento.py"]),
            "asistente_atrio_101214.py": patch_asistente(originals["asistente_atrio_101214.py"]),
        }
        for name, content in patched.items():
            compile(content, name, "exec")
    except Exception as exc:
        print(f"ERROR al preparar el parche: {type(exc).__name__}: {exc}")
        print("No se modificó ningún archivo.")
        return 3

    print("Validación previa: sintaxis correcta en los tres módulos.")
    print("Cambios previstos:")
    for name in TARGETS:
        print(" -", name)
    print("Sin cambios: centro.py, app.py, SISAE.zip, SQLite y documentos.")
    if args.dry_run:
        print("MODO --dry-run: no se escribió ningún archivo.")
        return 0

    backup_dir = root / "datos" / "versiones" / ("respaldo_asistente_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    backup_dir.mkdir(parents=True, exist_ok=False)
    for name, path in paths.items():
        shutil.copy2(path, backup_dir / name)

    temporales: dict[str, Path] = {}
    try:
        for name, path in paths.items():
            fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(root))
            temp_path = Path(temp_name)
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                stream.write(patched[name])
                stream.flush()
            temporales[name] = temp_path
        for name, path in paths.items():
            temporales[name].replace(path)
    except Exception as exc:
        # Restauración de emergencia desde el respaldo recién creado.
        for name, path in paths.items():
            saved = backup_dir / name
            if saved.exists():
                shutil.copy2(saved, path)
        for temp in temporales.values():
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
        print(f"ERROR al escribir. Se restauraron los tres archivos: {type(exc).__name__}: {exc}")
        print("Respaldo conservado en:", backup_dir)
        return 4

    print("REPARACIÓN APLICADA.")
    print("Respaldo:", backup_dir)
    print("Siguiente paso: reinicia ATRIO y prueba una pregunta de oferta, una de SISAE y una de documentos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
