from pathlib import Path

p = Path("reprogramacion.py")
lines = p.read_text(encoding="utf-8").splitlines()
out = []

for line in lines:
    stripped = line.lstrip()
    if (stripped.startswith('ws.cell(fila, 2).value = cambio.get("nombre_nuevo"') or 
        stripped.startswith('ws.cell(fila, 5).value = _a_date(cambio["inicio_nuevo"])') or 
        stripped.startswith('ws.cell(fila, 6).value = _a_date(cambio["fin_nuevo"])') or 
        stripped.startswith('ws.cell(fila, 7).value = float(cambio.get("horas_nuevas"') or 
        stripped.startswith('payload["nombre"] = cambio.get("nombre_nuevo"') or 
        stripped.startswith('payload["duracion"] = cambio.get("horas_nuevas"') or 
        stripped.startswith('payload["inicio"] = cambio["inicio_nuevo"]')):
        # Fuerza la indentación exacta a 16 espacios para que encaje en el bloque
        out.append("                " + stripped)
    else:
        out.append(line)

p.write_text("\n".join(out) + "\n", encoding="utf-8")
print("OK: ¡Indentación corregida! Reinicia Streamlit.")
