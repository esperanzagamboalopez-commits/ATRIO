"""Quita el filtro, la columna y las leyendas de Turno de Inicio SISAE V9."""
from pathlib import Path
import sys


def generar(texto):
    def cambiar(anterior, nuevo):
        nonlocal texto
        assert texto.count(anterior) == 1, anterior
        texto = texto.replace(anterior, nuevo)
    cambiar('Inicio SISAE · V9', 'Inicio SISAE · V10')
    inicio = texto.index("        horario = campos.get('HORARIO', '')")
    fin = texto.index('        nombres = ', inicio)
    texto = texto[:inicio] + texto[fin:]
    cambiar("'docente': docente, 'turno': turno, 'ambito': clase", "'docente': docente, 'ambito': clase")
    texto = texto.replace('filtros_docente_turno_cereso', 'filtros_docente_cereso')
    cambiar("        columnas = st.columns(3)\n        elegidos = {}", "        columnas = st.columns(2)\n        elegidos = {}")
    cambiar("('docente', 'turno', 'ambito')", "('docente', 'ambito')")
    cambiar("('Docente', 'Turno', 'CERESO (ACM)'), ('Todos los docentes', 'Todos los turnos', 'Todos los grupos')", "('Docente', 'CERESO (ACM)'), ('Todos los docentes', 'Todos los grupos')")
    cambiar("        st.caption('Turno según la marca M/V. Sin marca o si hay conflicto: por verificar. '\n                   'Sin marca CERESO/ACM no confirma que un grupo sea ajeno a CERESO.')", "        st.caption('Sin marca CERESO/ACM no confirma que un grupo sea ajeno a CERESO.')")
    assert texto.count("'Turno': g['turno'], ") == 2
    texto = texto.replace("'Turno': g['turno'], ", '').replace('_v9', '_v10')
    assert 'turno' not in texto.casefold()
    compile(texto, 'interfaz.py', 'exec')
    return texto


if __name__ == '__main__':
    origen, destino = map(Path, sys.argv[1:])
    nuevo = generar(origen.read_text(encoding='utf-8'))
    with destino.open('xb') as archivo:
        archivo.write(nuevo.encode('utf-8'))
