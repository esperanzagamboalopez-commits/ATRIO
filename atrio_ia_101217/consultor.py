"""Consultor interno libre (Fase 3, F3.1/F3.2): recupera evidencia local y
redacta con Gemini.

Solo lectura. Primero se recupera evidencia con las herramientas locales ya
verificadas; después Gemini redacta una respuesta libre SOLO con esa
evidencia. Si no hay evidencia suficiente, responde "no lo tengo" SIN llamar
a Gemini. Toda salida a Gemini pasa por privacidad.fragmentos_para_gemini
(F3.3): nunca salen datos personales ni credenciales.
"""
from __future__ import annotations

import re
import time
import unicodedata

from . import config as _config
from . import fuentes
from .prompts import SYSTEM_PROMPT

MAX_EVIDENCIA_CHARS = 6000
_MAX_FRAGMENTOS_MEMORIA = 3
_MAX_HISTORIAL = 3


def _norm(texto):
    """Normalizador local: mismo criterio que puente._norm."""
    t = unicodedata.normalize('NFKD', str(texto or '').casefold())
    return ' '.join(re.findall(r'[a-z0-9]+', ''.join(c for c in t if not unicodedata.combining(c))))


def _clave_gemini():
    """Lee la llave con el mismo patrón que asistente_atrio_101214._clave_gemini."""
    import os
    key = os.getenv('GEMINI_API_KEY', '').strip()
    if key:
        return key
    try:
        import streamlit as st
        return str(st.secrets.get('GEMINI_API_KEY', '') or '').strip()
    except Exception:
        return ''


def _pieza(texto, fuente, estado='verificado'):
    return {'texto': str(texto or ''), 'fuente': str(fuente or 'fuente local'),
            'estado': str(estado or 'verificado')}


def _texto_piezas(piezas):
    return '\n\n'.join(f"[{p['fuente']}]\n{p['texto']}" for p in piezas)


def _bloque_fuentes(piezas):
    lineas = ['**Fuentes:**']
    for p in piezas:
        lineas.append(f"- {p['fuente']} (estado: {p['estado']})")
    return '\n'.join(lineas)


def _registrar(pregunta, texto, piezas, modo):
    """Auditoría local de cada consulta (tabla nqueries de la Normateca)."""
    try:
        import normateca as N
        N.registrar_consulta(
            pregunta,
            {'answer': texto,
             'sources': [{'fuente': p['fuente'], 'texto': p['texto'][:700]} for p in piezas]},
            modo)
    except Exception as exc:
        print(f"[ATRIO Consultor] No se pudo registrar la consulta: {type(exc).__name__}: {exc}")


# ------------------------------------------------------------------ evidencia
def _aviso_ediciones(texto_oferta, C):
    """Sin N3.1, REG solo devuelve la primera edición: avisar si hay más."""
    m = re.search(r'^Curso: (.+)$', texto_oferta or '', re.M)
    if not m:
        return None
    try:
        import json as _json
        ruta = C.RES / 'OFERTA_EDUCATIVA.json'
        datos = _json.loads(ruta.read_text(encoding='utf-8-sig'))
    except Exception:
        return None
    nombre = _norm(m.group(1))
    ediciones = {(str(r.get('Inicio', '')), str(r.get('Costo', '')))
                 for r in datos if _norm(str(r.get('Curso', '') or '')) == nombre}
    if len(ediciones) > 1:
        return ('Hay más de una edición de este curso con distinto inicio/costo; '
                'sin el Paso 2 solo se muestra la primera.')
    return None


def _pieza_oferta(pregunta, C):
    try:
        import atrio_consultas_1012141 as REG
        texto = REG.buscar_en_oferta_pdf(pregunta)
    except Exception as exc:
        print(f"[ATRIO Consultor] Oferta: {type(exc).__name__}: {exc}")
        return None
    if not texto or not isinstance(texto, str):
        return None
    if texto.startswith(('No encontré', 'La base', 'Error', 'Dime el nombre', 'No hay cursos')):
        return None
    aviso = _aviso_ediciones(texto, C)
    if aviso:
        texto = texto + '\n\n' + aviso
    return _pieza(fuentes.anotar(texto, fuente='Oferta Educativa · OFERTA_EDUCATIVA.json',
                                 unidad='ediciones de curso', periodo='oferta vigente',
                                 corte='catálogo JSON sin verificar contra el PDF',
                                 estado='sin verificar multi-edición' if aviso else 'verificado'),
                  'Oferta Educativa · OFERTA_EDUCATIVA.json',
                  'sin verificar multi-edición' if aviso else 'verificado')


def _pieza_padron(pregunta, C):
    q = _norm(pregunta)
    if not any(w in q for w in ('docente', 'maestr', 'profesor', 'imparte')):
        return None
    try:
        import centro as _centro
        perfiles = _centro.profiles()
    except Exception as exc:
        print(f"[ATRIO Consultor] Padrón: {type(exc).__name__}: {exc}")
        return None
    for clave, prof in perfiles.items():
        if clave and clave in q:
            # Solo nombre/tipo/especialidad salen del padrón (F3.2/F3.3).
            # CURP, teléfono y correo NUNCA salen a Gemini.
            texto = (f"Docente: {prof.get('nombre', '')}\n"
                     f"Tipo: {prof.get('tipo', '')}\n"
                     f"Especialidad: {prof.get('especialidad', '') or 'no registrada'}")
            return _pieza(texto, 'Padrón docente · Plantilla_Datos_Docentes_PEA_CECATI31.xlsx')
    return None


def _pieza_pea_mce(pregunta, C):
    q = _norm(pregunta)
    if not any(w in q for w in ('pea', 'mce', 'pendiente', 'folio', 'constancia', 'autoriz')):
        return None
    try:
        import nucleo_atrio_101215 as core
        from contextlib import closing
        with closing(core.conectar(C.ROOT)) as db:
            texto = core.conteo(db, None, False, C.ROOT)
            grupos = core.grupos(db)
        hits = core.buscar(pregunta, grupos)[:5]
        lineas = [texto]
        for g in hits:
            try:
                st = C.status(g['id'])
                lineas.append(f"- {g.get('nombre', '')} ({g.get('hoja', '')}): "
                              f"PEA={st.get('doc', '')}, MCE={st.get('mce', '')}")
            except Exception:
                continue
        texto = '\n'.join(lineas)
    except Exception as exc:
        print(f"[ATRIO Consultor] PEA/MCE: {type(exc).__name__}: {exc}")
        return None
    return _pieza(fuentes.anotar(texto, fuente='Estados registrados de ATRIO',
                                 unidad='registros de grupos', periodo='ciclo vigente',
                                 corte='consulta en vivo', estado='verificado'),
                  'PEA/MCE · estados registrados', 'verificado')


def _pieza_acm(pregunta, C):
    q = _norm(pregunta)
    es_acm = any(w in q for w in ('acm', 'accion movil', 'asistencia'))
    try:
        import acm_consultas as ACM
    except Exception as exc:
        print(f"[ATRIO Consultor] ACM: {type(exc).__name__}: {exc}")
        return None
    if not es_acm:
        try:
            import acm_oficios as _OF
            nombres = [str(x.get('id', '')) for x in _OF.catalogo(C)]
            es_acm = any(_norm(n) and _norm(n) in q for n in nombres)
        except Exception:
            es_acm = False
    if not es_acm:
        return None
    try:
        texto = ACM.listar_oficios_acm(C) + '\n\n' + ACM.estado_formatos_acm(C)
        listas = ACM.listas_asistencia_indexadas(pregunta)
        if listas:
            texto += '\n\n' + listas
    except Exception as exc:
        print(f"[ATRIO Consultor] ACM: {type(exc).__name__}: {exc}")
        return None
    return _pieza(texto, 'ACM · oficios generados y formatos', 'verificado')


def recuperar_evidencia(pregunta, C, contexto=None):
    """Reúne piezas de evidencia local. Devuelve (piezas, faltantes).

    Orden (F3.2): normativa, puente SISAE, oferta, padrón, PEA/MCE, ACM,
    y siempre como complemento normateca + memoria documental. Cada llamada
    va en su propio try/except: una fuente caída nunca tumba la respuesta.
    Nunca usa REG.consultar_alumnos_sisae (conteo de discapacidad defectuoso
    y búsqueda parcial sin desambiguación): SISAE va solo por el puente.
    """
    piezas = []
    faltantes = []
    estado = dict(contexto or {})

    # (1) Normativa: la Normateca responde primero si la pregunta lo pide.
    es_normativa = False
    try:
        from asistente_atrio_101214 import _pide_normativa
        es_normativa = bool(_pide_normativa(pregunta))
    except Exception:
        es_normativa = False
    if es_normativa:
        try:
            import normateca as N
            r = N.answer(pregunta, {}, k=5)
            if r.get('sources'):
                piezas.append(_pieza(r['answer'], 'Normateca DGCFT · evidencia documental',
                                     r.get('confianza', 'verificado')))
            else:
                faltantes.append('Normateca: la biblioteca está vacía o sin el documento')
        except Exception as exc:
            print(f"[ATRIO Consultor] Normateca: {type(exc).__name__}: {exc}")

    # (2) SISAE, solo por el puente verificado.
    try:
        from atrio_ia_101217.puente import responder_primero
        r = responder_primero(pregunta, C, estado)
        if r is not None:
            texto, fuente, _est = r
            piezas.append(_pieza(texto, fuente))
    except Exception as exc:
        print(f"[ATRIO Consultor] Puente SISAE: {type(exc).__name__}: {exc}")

    # (3) Oferta educativa (REG, solo lectura del JSON; sin N3.1, 1ª edición).
    q = _norm(pregunta)
    if any(w in q for w in ('cuesta', 'precio', 'costo', 'vale', 'oferta')):
        p = _pieza_oferta(pregunta, C)
        if p is not None:
            piezas.append(p)

    # (4) Padrón docente (solo nombre/tipo/especialidad).
    p = _pieza_padron(pregunta, C)
    if p is not None:
        piezas.append(p)

    # (5) PEA y MCE (estados y conteos confirmados).
    p = _pieza_pea_mce(pregunta, C)
    if p is not None:
        piezas.append(p)

    # (6) ACM (oficios generados, formatos, listas indexadas).
    p = _pieza_acm(pregunta, C)
    if p is not None:
        piezas.append(p)

    # (7) Complemento: normateca + memoria documental, siempre.
    if not es_normativa:
        try:
            import normateca as N
            r = N.answer(pregunta, {}, k=5)
            if r.get('sources'):
                piezas.append(_pieza(r['answer'], 'Normateca DGCFT · evidencia documental',
                                     r.get('confianza', 'verificado')))
        except Exception as exc:
            print(f"[ATRIO Consultor] Normateca: {type(exc).__name__}: {exc}")
    try:
        import indexador_conocimiento as IDX
        for top in IDX.buscar_en_memoria_top(pregunta, k=_MAX_FRAGMENTOS_MEMORIA):
            piezas.append(_pieza(top['fragmento'],
                                 f"Centro de Conocimiento · {top['archivo']}"))
    except Exception as exc:
        print(f"[ATRIO Consultor] Memoria documental: {type(exc).__name__}: {exc}")

    return piezas, faltantes


# --------------------------------------------------------------------- Gemini
def _es_temporal(exc):
    codigo = str(getattr(exc, 'code', '') or getattr(exc, 'status_code', ''))
    mensaje = str(exc)
    return codigo in ('429', '503') or bool(
        re.search(r'\b(?:429|503|UNAVAILABLE|RESOURCE_EXHAUSTED)\b', mensaje, re.I))


def _cuota_agotada(exc):
    codigo = str(getattr(exc, 'code', '') or getattr(exc, 'status_code', ''))
    mensaje = str(exc)
    return (('429' in codigo or bool(re.search(r'\b429\b', mensaje)))
            and bool(re.search(r'quota exceeded|daily|per day|billing|insufficient quota',
                              mensaje, re.I)))


def _llamar_gemini(prompt, clave):
    """Cadena de modelos de Fase 1 (centro.MODELOS_GENERACION, presupuesto 480 s).

    Un intento por modelo (INTENTOS_POR_MODELO = 1): 429/503 pasa al siguiente
    modelo; cuota agotada para y avisa, no insiste. Sin sueño entre modelos
    (igual que la cadena de centro.generate). Devuelve el texto o None.
    """
    import centro as _centro
    from google import genai
    from google.genai import types
    modelos = list(getattr(_centro, 'MODELOS_GENERACION', ['gemini-flash-latest']))
    presupuesto = int(getattr(_centro, 'PRESUPUESTO_GENERACION_SEG', 480))
    try:
        cliente = genai.Client(api_key=clave,
                               http_options=types.HttpOptions(timeout=240000))
    except TypeError:
        cliente = genai.Client(api_key=clave)
    configuracion = {'temperature': 0.3}
    inicio = time.monotonic()
    for modelo in modelos:
        if time.monotonic() - inicio > presupuesto:
            print('[ATRIO Consultor] Se agotó el presupuesto de tiempo de la cadena de modelos.')
            return None
        try:
            resp = cliente.models.generate_content(model=modelo, contents=prompt,
                                                   config=configuracion)
            texto = getattr(resp, 'text', None) or ''
            if texto.strip():
                return texto
            print(f'[ATRIO Consultor] El modelo {modelo} no devolvió contenido.')
        except Exception as exc:
            if _cuota_agotada(exc):
                raise RuntimeError('Gemini indicó límite de cuota (429). '
                                   'No se seguirán haciendo solicitudes.') from None
            print(f'[ATRIO Consultor] El modelo {modelo} falló '
                  f'({type(exc).__name__}: {str(exc)[:120]}). Probando el siguiente...')
            continue
    return None


def _construir_prompt(pregunta, evidencia, historial=None):
    partes = [SYSTEM_PROMPT,
              '\n## Evidencia recuperada (única fuente para responder)\n',
              evidencia]
    if historial:
        partes.append('\n## Preguntas anteriores (solo contexto, sin respuestas)\n'
                      + '\n'.join(f'- {p}' for p in historial[-_MAX_HISTORIAL:]))
    partes.append('\n## Pregunta\n' + str(pregunta))
    partes.append('\nResponde en español, con tus palabras, SOLO con la evidencia de '
                  'arriba. Cita cada dato con su etiqueta [fuente]. Si la evidencia '
                  'no cubre la pregunta, responde "No lo tengo en [fuente]" e indica '
                  'qué documento o dato falta. No completes con conocimiento general.')
    return '\n'.join(partes)


def _respuesta_fundamentada(respuesta, evidencia, piezas):
    """La respuesta debe citar ≥1 fuente entregada y no introducir cifras
    que no estén en la evidencia. Si no, se descarta (F3.1)."""
    resp = str(respuesta or '')
    resp_norm = resp.lower()
    etiquetas = [str(p.get('fuente', '') or '') for p in piezas]
    citada = any(e.lower() in resp_norm for e in etiquetas if e) or 'fuente' in resp_norm
    if not citada:
        return False
    for token in re.findall(r'\b\d+(?:[/.-]\d+)+\b|\b\d{2,}\b', resp):
        if token not in evidencia:
            return False
    return True


def _respuesta_local(piezas, estado, aviso=None):
    texto = ''
    if aviso:
        texto += aviso + '\n\n'
    texto += _texto_piezas(piezas) + '\n\n' + _bloque_fuentes(piezas)
    return texto, 'Consultor libre · local', dict(estado)


def _respuesta_contacto_local(pregunta, estado):
    """F3.9: un dato de contacto (teléfono, correo, CURP) se responde en
    local, desde el padrón, y NUNCA pasa por Gemini. Devuelve None si la
    pregunta no pide un dato de contacto o el docente no está en el padrón:
    entonces sigue el flujo normal del consultor."""
    palabras = set(_norm(pregunta).split())
    if not palabras & {'telefono', 'tel', 'correo', 'email', 'curp', 'contacto', 'celular'}:
        return None
    try:
        import centro as _centro
        perfiles = _centro.profiles()
    except Exception as exc:
        print(f"[ATRIO Consultor] Contacto local: {type(exc).__name__}: {exc}")
        return None
    q = _norm(pregunta)
    for clave, prof in perfiles.items():
        if clave and clave in q:
            lineas = [f"Docente: {prof.get('nombre', '')} ({prof.get('tipo', '')})"]
            for etiqueta, campo in (('Teléfono', 'telefono'), ('Correo', 'correo'), ('CURP', 'curp')):
                valor = str(prof.get(campo, '') or '').strip()
                lineas.append(f"{etiqueta}: {valor if valor else 'no registrado en el padrón'}")
            texto = ('\n'.join(lineas)
                     + '\n\nDato del padrón docente, en local; no se envió a Gemini.')
            _registrar(pregunta, texto, [_pieza(texto, 'Padrón docente · local')],
                       'Consultor libre · local')
            return texto, 'Consultor libre · local', dict(estado)
    return None


def responder_consultor(pregunta, C, contexto=None, historial=None):
    """Contrato de 3 elementos (texto, fuente, estado). None solo si algo
    inesperado impide responder: el llamador cae a la ruta local."""
    estado = dict(contexto or {})
    # F3.9: un dato de contacto se responde en local, desde el padrón,
    # sin pasar por Gemini. Si no hay dato, se sigue el flujo normal.
    try:
        r = _respuesta_contacto_local(pregunta, estado)
        if r is not None:
            return r
    except Exception as exc:
        print(f"[ATRIO Consultor] Contacto local: {type(exc).__name__}: {exc}")
    try:
        piezas, faltantes = recuperar_evidencia(pregunta, C, contexto)
    except Exception as exc:
        print(f"[ATRIO Consultor] Recuperación de evidencia: {type(exc).__name__}: {exc}")
        return None
    if not piezas:
        texto = 'No lo tengo en las fuentes locales de ATRIO.'
        if faltantes:
            texto += ' Falta: ' + '; '.join(faltantes) + '.'
        _registrar(pregunta, texto, [], 'Consultor libre · sin evidencia')
        return texto, 'Consultor libre · sin evidencia', estado

    # Sin autorización expresa (F3.3) o sin llave: evidencia local, sin Gemini.
    if not bool(getattr(_config, 'GEMINI_EXTERNO_HABILITADO', False)):
        texto, fuente, est = _respuesta_local(
            piezas, estado,
            aviso='El modo libre no está autorizado; respondo solo con las fuentes locales.')
        _registrar(pregunta, texto, piezas, 'Consultor libre · local')
        return texto, fuente, est
    clave = _clave_gemini()
    if not clave:
        texto, fuente, est = _respuesta_local(
            piezas, estado,
            aviso='No hay llave Gemini configurada; respondo solo con las fuentes locales.')
        _registrar(pregunta, texto, piezas, 'Consultor libre · local')
        return texto, fuente, est

    try:
        from .privacidad import fragmentos_para_gemini
        evidencia = fragmentos_para_gemini(piezas, pregunta)
    except (ValueError, TypeError) as exc:
        texto, fuente, est = _respuesta_local(
            piezas, estado,
            aviso=f'No se pudo preparar la evidencia para Gemini ({exc}); '
                  'respondo solo con las fuentes locales.')
        _registrar(pregunta, texto, piezas, 'Consultor libre · local')
        return texto, fuente, est

    try:
        prompt = _construir_prompt(pregunta, evidencia, historial)
        texto_gemini = _llamar_gemini(prompt, clave)
    except RuntimeError as exc:
        texto, fuente, est = _respuesta_local(
            piezas, estado,
            aviso=f'{exc} Respondo solo con las fuentes locales.')
        _registrar(pregunta, texto, piezas, 'Consultor libre · local')
        return texto, fuente, est
    except Exception as exc:
        print(f"[ATRIO Consultor] Gemini: {type(exc).__name__}: {exc}")
        texto, fuente, est = _respuesta_local(
            piezas, estado,
            aviso='Gemini no disponible en este momento; respondo solo con las fuentes locales.')
        _registrar(pregunta, texto, piezas, 'Consultor libre · local')
        return texto, fuente, est

    if texto_gemini and _respuesta_fundamentada(texto_gemini, evidencia, piezas):
        texto = texto_gemini.rstrip() + '\n\n' + _bloque_fuentes(piezas)
        _registrar(pregunta, texto, piezas, 'Consultor libre · Gemini')
        return texto, 'Consultor libre · Gemini', estado

    texto = ('Gemini no fundamentó la respuesta; te muestro la evidencia local:\n\n'
             + _texto_piezas(piezas) + '\n\n' + _bloque_fuentes(piezas))
    _registrar(pregunta, texto, piezas, 'Consultor libre · evidencia local')
    return texto, 'Consultor libre · evidencia local', estado
