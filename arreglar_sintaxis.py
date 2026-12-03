from pathlib import Path

p = Path("reprogramacion.py")
txt = p.read_text(encoding="utf-8")

start_marker = "def _actualizar_excel_y_db_impl(cambios, excel_path=None):"
end_marker = "def _actualizar_excel_y_db(cambios, excel_path=None):"

start_idx = txt.find(start_marker)
end_idx = txt.find(end_marker)

if start_idx != -1 and end_idx != -1:
    nueva_funcion = """def _actualizar_excel_y_db_impl(cambios, excel_path=None):
    import tempfile
    import shutil
    import os
    
    excel = C.RES / "PROGRAMACION DE CURSOS.xlsx"
    if not excel.is_file():
        raise FileNotFoundError(f"No se encontró la programación: {excel}")

    wb = load_workbook(excel)
    try:
        for cambio in cambios:
            hoja, fila = cambio["hoja"], int(cambio["fila"])
            if hoja not in wb.sheetnames or fila < 1 or fila > wb[hoja].max_row:
                raise ValueError(f"No se encontró la fila original del curso {cambio['curso']}.")
            ws = wb[hoja]

            ws.cell(fila, 2).value = cambio.get("nombre_nuevo", cambio["curso"])
            y, m, d = cambio["inicio_nuevo"].split("-")
            ws.cell(fila, 5).value = datetime(int(y), int(m), int(d))
            y, m, d = cambio["fin_nuevo"].split("-")
            ws.cell(fila, 6).value = datetime(int(y), int(m), int(d))
            ws.cell(fila, 7).value = float(cambio.get("horas_nuevas", cambio["horas"]))

        marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = C.ARCH / f"PROGRAMACION_BACKUP_{marca}.xlsx"
        shutil.copy2(excel, backup)

        # Guardar en un temporal y forzar copia sobre el original
        fd, temp_path = tempfile.mkstemp(suffix=".xlsx", dir=str(excel.parent))
        os.close(fd)
        wb.save(temp_path)
        
        # Cerrar el workbook antes de copiar
        wb.close()
        
        # Forzar la copia del temporal sobre el archivo real
        shutil.copyfile(temp_path, excel)
        os.unlink(temp_path)

        # Actualizar SQLite
        operation_id = str(uuid.uuid4())
        with C.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            for cambio in cambios:
                row = conn.execute("SELECT payload FROM groups WHERE id=?", (cambio["id"],)).fetchone()
                if row:
                    payload = json.loads(row["payload"])
                    payload["nombre"] = cambio.get("nombre_nuevo", cambio["curso"])
                    payload["duracion"] = cambio.get("horas_nuevas", cambio["horas"])
                    payload["inicio"] = cambio["inicio_nuevo"]
                    payload["fin"] = cambio["fin_nuevo"]
                    nueva_huella = C.fingerprint(payload)
                    conn.execute("UPDATE groups SET fingerprint=?, payload=? WHERE id=?", 
                                 (nueva_huella, json.dumps(payload, ensure_ascii=False, default=str), cambio["id"]))

            conn.execute("INSERT INTO events(at,group_id,action,payload) VALUES(?,?,?,?)",
                (C.now(), None, "Reprogramación aplicada", json.dumps({
                    "grupos_actualizados": len(cambios), "respaldo": str(backup),
                    "archivo": str(excel), "operation_id": operation_id,
                }, ensure_ascii=False)))

        C.set_setting('programacion_sha256', C.sha(excel.read_bytes()))

        # Verificar que el archivo no se haya corrompido
        with open(excel, 'rb') as f:
            datos_frescos = f.read()
        if not datos_frescos.startswith(b'PK'):
            raise ValueError("El archivo Excel se corrompió al guardar.")

        return backup, excel
        
    except Exception as e:
        try:
            wb.close()
        except Exception:
            pass
        raise e

"""
    # Reemplazar el bloque
    txt = txt[:start_idx] + nueva_funcion + txt[end_idx:]
    p.write_text(txt, encoding="utf-8")
    print("OK: ¡Función reemplazada con éxito y sintaxis corregida!")
else:
    print("ERROR: No se encontraron los marcadores de función en el archivo.")
