"""Consultas ACM (Fase 3, F3.7): solo lectura de oficios generados y formatos.

No genera ni modifica oficios ni listas. Que exista el archivo de una lista
NO significa que la lista se haya entregado: la entrega es un hecho que solo
confirma la Jefa de Capacitación; el consultor lo dice así, nunca lo afirma.
"""
from __future__ import annotations

from pathlib import Path


def _nombres_archivo(carpeta):
    try:
        return sorted(p.name for p in Path(carpeta).iterdir() if p.is_file())
    except Exception:
        return []


def listar_oficios_acm(C, institucion=None, docente=None):
    """Oficios ACM generados en datos/salidas/acm/ (metadatos del nombre)."""
    archivos = _nombres_archivo(C.OUT / 'acm')
    if not archivos:
        return 'No hay oficios ACM generados registrados en datos/salidas/acm/.'
    if institucion:
        clave = str(institucion).strip().lower()
        archivos = [a for a in archivos if clave in a.lower()]
    if docente:
        clave = str(docente).strip().lower()
        archivos = [a for a in archivos if clave in a.lower()]
    if not archivos:
        return 'No hay oficios ACM generados que coincidan con ese filtro.'
    lineas = [f'- {a}' for a in archivos[:20]]
    mas = f'\n... y {len(archivos) - 20} más.' if len(archivos) > 20 else ''
    return 'Oficios ACM generados:\n' + '\n'.join(lineas) + mas


def estado_formatos_acm(C):
    """Comprueba los 3 formatos ACM en datos/recursos/acm/."""
    nombres = {'Presentación': 'Formato_Presentacion.docx',
               'Vinculación': 'Formato_Vinculacion.docx',
               'Asignación': 'Formato_Asignacion.docx'}
    lineas = []
    faltan = []
    for tipo, archivo in nombres.items():
        existe = (C.RES / 'acm' / archivo).is_file()
        lineas.append(f"- {tipo} ({archivo}): {'existe' if existe else 'FALTA'}")
        if not existe:
            faltan.append(tipo)
    if faltan:
        lineas.append('Faltan los formatos: ' + ', '.join(faltan)
                      + '. Sin ellos, el módulo ACM no puede generar esos oficios.')
    return '\n'.join(lineas)


def listas_asistencia_indexadas(pregunta):
    """Listas de asistencia vía el índice documental (no hay carpeta propia).

    Las listas generadas con panel_listas solo se descargan, no se guardan;
    la única vía del consultor es el índice documental. Que exista el archivo
    de una lista NO significa que se haya entregado.
    """
    import indexador_conocimiento as IDX
    top = IDX.buscar_en_memoria_top(pregunta, k=3)
    listas = [p for p in top if 'asistencia' in p['archivo'].lower()]
    if not listas:
        return ''
    lineas = ['Listas de asistencia en el índice documental:']
    for p in listas:
        lineas.append(f"- {p['archivo']}")
    lineas.append('Que la lista exista en el índice no significa que se haya entregado: '
                  'la entrega solo la confirma la Jefa de Capacitación.')
    return '\n'.join(lineas)
