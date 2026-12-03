import json
from pathlib import Path
from datetime import date, timedelta

p = Path("datos/recursos/DIAS_SIN_CLASE.json")

# LISTA OFICIAL PROPORCIONADA POR LA USUARIA
fechas_inhabiles = [
    # 2026
    "2026-09-16", # Independencia
    "2026-11-02", # Día de Muertos
    "2026-11-16", # Revolución
    
    # Diciembre 2026 (Vacaciones)
    "2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26", 
    "2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31",
    
    # Enero 2027
    "2027-01-01", # Año Nuevo
    "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05", # Vacaciones
    
    # Febrero 2027
    "2027-02-01", # Constitución
    
    # Marzo 2027
    "2027-03-15", # Benito Juárez
    "2027-03-21", "2027-03-22", "2027-03-23", "2027-03-24", "2027-03-25", "2027-03-26", "2027-03-27", 
    "2027-03-28", "2027-03-29", "2027-03-30", "2027-03-31", # Benito Juárez / Semana Santa
    
    # Abril 2027
    "2027-04-01", "2027-04-02", "2027-04-03", "2027-04-04", # Vacaciones
    
    # Mayo 2027
    "2027-05-01", # Día del Trabajo
    "2027-05-05", # Batalla de Puebla
    "2027-05-15"  # Día del Maestro
]

# Agregar automáticamente todos los domingos del ciclo
inicio = date(2026, 8, 1)
fin = date(2027, 7, 31)
actual = inicio
while actual <= fin:
    if actual.weekday() == 6: # 6 = Domingo
        fechas_inhabiles.append(actual.isoformat())
    actual += timedelta(days=1)

# Guardar el archivo final ordenado y sin duplicados
p.write_text(json.dumps(sorted(list(set(fechas_inhabiles))), indent=2, ensure_ascii=False), encoding="utf-8")

print(f"OK: ¡Lista oficial cargada con éxito! Total de días inhábiles (incluyendo domingos): {len(fechas_inhabiles)}")
