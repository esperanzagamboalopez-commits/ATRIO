from pathlib import Path

p = Path("calendario.py")
if not p.exists():
    print("ERROR: No se encontró calendario.py")
    exit(1)

lines = p.read_text(encoding="utf-8").splitlines()
start_idx = -1
end_idx = -1

for i, line in enumerate(lines):
    if "for tipo, ev in actividades_dia:" in line:
        start_idx = i
        break

if start_idx != -1:
    if start_idx > 0 and "with st.container(height=550):" in lines[start_idx-1]:
        print("OK: La sección de la agenda ya tiene el límite de altura aplicado.")
        exit(0)
        
    for i in range(start_idx, len(lines)):
        if "_abrir_modulo(modulo)" in lines[i]:
            end_idx = i
            break

if start_idx != -1 and end_idx != -1:
    indent = len(lines[start_idx]) - len(lines[start_idx].lstrip())
    indent_str = " " * indent

    new_lines = []
    new_lines.extend(lines[:start_idx])
    new_lines.append(f"{indent_str}with st.container(height=550):")

    for i in range(start_idx, end_idx + 1):
        if lines[i].strip():
            new_lines.append("    " + lines[i])
        else:
            new_lines.append(lines[i])

    new_lines.extend(lines[end_idx + 1:])
    
    p.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print("OK: ¡Éxito! La agenda ahora tiene un límite de altura y scroll.")
else:
    print("ERROR: No se pudo encontrar el bloque de la agenda.")
