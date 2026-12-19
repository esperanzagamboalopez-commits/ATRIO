"""Genera la interfaz V9 a partir de la interfaz V8 verificada y sus funciones de filtro."""
from hashlib import sha256
from pathlib import Path
from textwrap import indent
import sys


def generar(interfaz_v8, filtros):
    assert sha256(interfaz_v8.encode()).hexdigest() == '5d511fbf5a5ecb075a70a9c8976fc6d7a076b28f283b4497c6ea8212ce1c8d55'
    def replace(antes, despues):
        nonlocal interfaz_v8
        assert interfaz_v8.count(antes) == 1, antes
        interfaz_v8 = interfaz_v8.replace(antes, despues)
    replace('    VERSION_INICIO = "Inicio SISAE · V8"', '    VERSION_INICIO = "Inicio SISAE · V9"')
    replace('    def _cargar_corte(ruta):', indent(filtros[filtros.index('def atributos_filtro'):].rstrip(), '    ') + '\n\n    def _cargar_corte(ruta):')
    replace("                'identidades': [],", "                'identidades': [], **atributos_filtro(fila, es_sisae=True),")
    replace('        conteos, ambiguas = _conteos(seleccion)', "        seleccion = filtros_docente_turno_cereso(grupos, 'sisae_v9_' + digest[:12])\n        seleccion = [g for g in seleccion if (periodo is None or periodo == g['periodo'])\n                    and (esp is None or esp == g['esp'])]\n        conteos, ambiguas = _conteos(seleccion)")
    replace("        seleccion = [g for g in grupos if (periodo is None or periodo == g['periodo'])\n                    and (esp is None or esp == g['esp'])]\n", '')
    replace("                           'Especialidad': rotulo_esp(g['esp']), 'Inscripciones': len(g['identidades'])}", "                           'Especialidad': rotulo_esp(g['esp']), 'Docente': g['docente'],\n                           'Turno': g['turno'], 'CERESO (ACM)': g['ambito'], 'Inscripciones': len(g['identidades'])}")
    replace('        detalle = defaultdict(list)\n        for g in grupos:', "        detalle = defaultdict(list)\n        grupos = filtros_docente_turno_cereso(\n            [{**g, **atributos_filtro(g)} for g in grupos], 'programacion_v9')\n        for g in grupos:")
    replace("                                  'Horario': _texto(g.get('horario'), 'Por verificar'), 'Estado': estado})", "                                  'Horario': _texto(g.get('horario'), 'Por verificar'), 'Estado': estado,\n                                  'Docente': g['docente'], 'Turno': g['turno'], 'CERESO (ACM)': g['ambito']})")
    compile(interfaz_v8, 'interfaz.py', 'exec')
    return interfaz_v8


if __name__ == '__main__':
    v8, filtros, destino = map(Path, sys.argv[1:])
    with destino.open('xb') as salida:
        salida.write(generar(v8.read_text(encoding='utf-8'), filtros.read_text(encoding='utf-8')).encode())
