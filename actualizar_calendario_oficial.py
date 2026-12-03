import json
from pathlib import Path

p = Path("datos/recursos/DIAS_SIN_CLASE.json")
if not p.exists():
    print("ERROR: No se encontró DIAS_SIN_CLASE.json")
    exit(1)

try:
    fechas = json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(fechas, list):
        fechas = []
except Exception:
    fechas = []

# Listado completo extraído del Calendario Oficial 2026-2027
nuevas_fechas = [
    # Julio 2026 (Receso de verano)
    "2026-07-13", "2026-07-14", "2026-07-15", "2026-07-16", "2026-07-17", "2026-07-18", "2026-07-19",
    "2026-07-20", "2026-07-21", "2026-07-22", "2026-07-23", "2026-07-24", "2026-07-25", "2026-07-26",
    "2026-07-27", "2026-07-28", "2026-07-29", "2026-07-30", "2026-07-31",
    # Septiembre 2026
    "2026-09-16", # Día inhábil
    # Noviembre 2026
    "2026-11-02", # Día inhábil
    "2026-11-16", # Día inhábil
    "2026-11-17", "2026-11-18", "2026-11-19", # SAA
    # Diciembre 2026 (Vacaciones)
    "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27",
    "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31",
    # Enero 2027 (Vacaciones)
    "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07", "2027-01-08",
    "2027-01-30", # Día inhábil
    # Febrero 2027
    "2027-02-01", # Día inhábil
    "2027-02-08", # Día inhábil
    # Marzo 2027
    "2027-03-15", # Día inhábil
    "2027-03-22", "2027-03-23", "2027-03-24", "2027-03-25", "2027-03-26", "2027-03-27", "2027-03-28", "2027-03-29", "2027-03-30", "2027-03-31", # Vacaciones
    # Abril 2027
    "2027-04-01", "2027-04-02", "2027-04-03", "2027-04-04", # Vacaciones
    # Mayo 2027
    "2027-05-01", "2027-05-05", "2027-05-10", "2027-05-15", # Días inhábiles
    # Junio 2027
    "2027-06-14", "2027-06-16" # Días inhábiles
]

for f in nuevas_fechas:
    if f not in fechas:
        fechas.append(f)

fechas = sorted(list(set(fechas)))
p.write_text(json.dumps(fechas, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"OK: ¡Calendario oficial 2026-2027 cargado! Total de días inhábiles: {len(fechas)}")
