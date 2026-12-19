"""Construye interfaz.py V8 sin tocar el tablero del que depende Pendientes.

Uso en una copia de código: python parche_interfaz_v8.py INTERFAZ_ORIGINAL TABLERO_V8 SALIDA_NUEVA
INTERFAZ_ORIGINAL: interfaz.py de inicio-sisae-v7.
TABLERO_V8: tablero_inicio.py del commit e8029bfd1ded06cffc8ad7339f22ce2d1f3bf376.
"""
import hashlib
from pathlib import Path
import sys
from textwrap import indent


def normalizado(path):
    return path.read_text(encoding='utf-8-sig')


def construir(original, v8):
    assert hashlib.sha256(original.encode()).hexdigest() == '88f1d49636e3bacafc91270930e263088b87b95c8d7324981264c281362e3b58'
    assert hashlib.sha256(v8.encode()).hexdigest() == '31b37877ebf11987fd26489b73b6e3b49c17dd4df0cf7fe695d31aaa29bc573e'
    viejo = '    st.iframe(home_html(data, alerts, dark, soft, strong, today), height=980)'
    assert original.count(viejo) == 1
    cuerpo = v8[v8.index('VERSION_INICIO = '):]
    imports = ('import calendar\nfrom collections import Counter, defaultdict\nfrom datetime import date\n'
               'import io\nimport struct\nimport unicodedata\nimport zipfile\nimport centro as C\nimport cortes\n')
    salida = original.replace(viejo, '    _inicio_sisae_v8(data, today)')
    salida += '\n\ndef _inicio_sisae_v8(data, today):\n'
    salida += indent(imports + '\n' + cuerpo + '\nrender(data, today)\n', '    ')
    compile(salida, 'interfaz.py', 'exec')
    return salida.encode('utf-8')


if __name__ == '__main__':
    anterior, v8, salida = map(Path, sys.argv[1:])
    with salida.open('xb') as archivo:
        archivo.write(construir(normalizado(anterior), normalizado(v8)))
