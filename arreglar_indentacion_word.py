from pathlib import Path

p = Path("reprogramacion.py")
if not p.exists():
    print("ERROR: No se encontró reprogramacion.py")
    exit(1)

lines = p.read_text(encoding="utf-8").splitlines()
out = []
in_block = False

for line in lines:
    # Cuando encontramos el botón de aplicar
    if 'if st.button("✅ Aplicar y guardar en Excel"' in line:
        out.append(line)
        in_block = True
        continue
    
    if in_block:
        # Si llegamos al final del bloque de error, lo alineamos y terminamos
        if 'st.error(f"No se aplicaron los cambios: {exc}")' in line:
            out.append("    " + line)
            in_block = False
        elif line.strip() == "":
            out.append(line)
        else:
            # A todas las líneas del try...except les agregamos 4 espacios
            out.append("    " + line)
    else:
        out.append(line)

p.write_text("\n".join(out) + "\n", encoding="utf-8")
print("OK: ¡Indentación corregida! Ahora el código está alineado y listo.")
