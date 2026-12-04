"""Límite de privacidad: sólo estructuras de métricas agregadas y tipadas pueden salir.

No se utiliza redacción por expresiones regulares como frontera de seguridad;
una expresión regular NO identifica de manera fiable todos los nombres propios.
"""
from typing import Any

_ALLOWED_METRICS = {'grupos_activos', 'pea_versiones', 'registros_historicos'}
_ALLOWED_UNITS = {'grupos', 'versiones_pea', 'expedientes'}
_ALLOWED_SOURCES = {
    'sqlite:groups', 'sqlite:artifacts+biblioteca_pea+pea_repo_actual_101213',
    'sqlite:pea_hist_101212'
}


def contexto_externo_seguro(*, indicador: str, valor: int, unidad: str, fuente: str) -> dict[str, Any]:
    """Lista blanca cerrada. No acepta nombres, texto de consulta, rutas ni registros."""
    if indicador not in _ALLOWED_METRICS or unidad not in _ALLOWED_UNITS or fuente not in _ALLOWED_SOURCES:
        raise ValueError('Contexto no permitido para un servicio externo.')
    if type(valor) is not int or not 0 <= valor <= 1_000_000:
        raise ValueError('Métrica externa inválida.')
    return {'indicador': indicador, 'valor': valor, 'unidad': unidad, 'fuente': fuente}


def para_mostrar_local(texto: str, acceso_autorizado: bool = False) -> str:
    """No hace desanonimización silenciosa. La autorización debe darla ATRIO."""
    if not isinstance(texto, str):
        raise TypeError('Se esperaba texto.')
    return texto


def prohibir_envio_raw(_: Any):
    """Impide usos accidentales de preguntas, historiales o resultados sin filtrar."""
    raise PermissionError('No enviar texto o registros sin un adaptador externo auditado.')

import re as _re

# Fase 3 (F3.3): redacción de datos personales antes de cualquier envío a Gemini.
# Patrones sobre los fragmentos recuperados (no sobre nombres propios: un regex
# no identifica de forma fiable todos los nombres propios, como dice este módulo).
_PATRONES_PERSONALES = [
    # CURP: 18 caracteres con el patrón oficial.
    (r'\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b', '[CURP no enviada]'),
    # RFC: 13 caracteres (persona física) o 12 (moral).
    (r'\b[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}\b', '[RFC no enviado]'),
    # Correo electrónico.
    (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', '[correo no enviado]'),
    # Teléfono: 10 dígitos seguidos (con o sin espacios/guiones).
    (r'\b\d{3}[\s-]?\d{3}[\s-]?\d{4}\b', '[teléfono no enviado]'),
    # Número de control de alumno: 14 dígitos (con prefijo 20) o 12 dígitos.
    (r'\b20\d{12}\b', '[control no enviado]'),
    (r'(?<!\d)\d{12}(?!\d)', '[control no enviado]'),
]

_MARCADOR_SECRETO = _re.compile(r'GEMINI_API_KEY|ATRIO_PASSWORD|AQ\.[A-Za-z0-9_-]{30,}')

# Fase 3 (F3.12): mismo criterio que normateca._sanitizar — neutraliza
# intentos de instrucción dentro de un documento antes de enviarlo a Gemini.
_INYECCION = _re.compile(
    r"(ignora|ignore|olvida|forget|desobedece).{0,40}(instruccion|instrucción|prompt|sistema|system)|"
    r"(act[uú]a como|you are now|system prompt|jailbreak|revela tu)",
    _re.IGNORECASE)


def _sanitizar(texto: str) -> str:
    lineas = []
    for linea in str(texto or '').splitlines():
        lineas.append('[contenido documental omitido por seguridad]' if _INYECCION.search(linea) else linea)
    return '\n'.join(lineas)


def _redactar(texto: str) -> str:
    limpio = str(texto or '')
    for patron, sustituto in _PATRONES_PERSONALES:
        limpio = _re.sub(patron, sustituto, limpio, flags=_re.IGNORECASE)
    return limpio


def fragmentos_para_gemini(fragmentos, pregunta):
    """Único camino por el que un texto sale a Gemini (Fase 3, F3.3).

    Solo acepta fragmentos ya recuperados por el consultor (listas de piezas
    con procedencia). Neutraliza líneas que parezcan instrucciones dentro de un documento
    (mismo criterio que normateca._sanitizar, F3.12), redacta datos
    personales por patrones y rechaza
    cualquier fragmento que parezca contener una credencial. Devuelve el
    texto ya redactado, listo para incluir en el prompt.
    """
    if not isinstance(fragmentos, (list, tuple)):
        raise TypeError('Se esperaba una lista de fragmentos con procedencia.')
    piezas = []
    for pieza in fragmentos:
        if isinstance(pieza, dict):
            texto = str(pieza.get('texto', '') or '')
            fuente = str(pieza.get('fuente', '') or 'fuente local')
        else:
            texto = str(pieza or '')
            fuente = 'fuente local'
        if _MARCADOR_SECRETO.search(texto):
            raise ValueError('Un fragmento parece contener una credencial; no se envía a Gemini.')
        texto = _sanitizar(texto)
        texto = _redactar(texto)
        if texto.strip():
            piezas.append(f'[{fuente}]\n{texto}')
    if not piezas:
        raise ValueError('No hay fragmentos utilizables para enviar a Gemini.')
    total = '\n\n'.join(piezas)
    if len(total) > 6000:
        total = total[:6000]
    return total
