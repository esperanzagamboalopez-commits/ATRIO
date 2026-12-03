from datetime import date, datetime
from zoneinfo import ZoneInfo
import html
import hashlib

import streamlit as st
import tema
import centro as C
import calendario as CAL
from motor_pendientes import construir_pendientes, prioridades_del_dia

def _saludo():
    ahora = datetime.now(ZoneInfo("America/Mexico_City"))
    return "Buenos días" if ahora.hour < 12 else "Buenas tardes" if ahora.hour < 20 else "Buenas noches"

def _metricas_sisae():
    ruta = C.RES / "SISAE.zip"
    if not ruta.is_file():
        return {"disponible": False, "inscripciones": None, "corte": "Sin corte cargado"}
    try:
        raw = ruta.read_bytes()
        tablas = C.sisae_bytes(raw)
        inscripciones = tablas["INSCRIPCION.DBF"]
        digest = C.sha(raw)
        fecha = C.setting("corte_" + digest, {}).get("date") or "Fecha sin verificar"
        return {"disponible": True, "inscripciones": len(inscripciones), "corte": str(fecha)}
    except Exception:
        return {"disponible": False, "inscripciones": None, "corte": "No se pudo leer el corte"}

def cargar_tareas(grupos, hoy):
    estados = {str(g["id"]): C.status(g["id"]) for g in grupos}
    school = C.setting("hojas03_school", {}) or {}
    credenciales = C.setting("hojas03_credentials", {}) or {}
    festivos = []
    ruta_festivos = C.ruta_dias_sin_clase()
    if ruta_festivos and ruta_festivos.is_file():
        try:
            import json
            festivos = json.loads(ruta_festivos.read_text(encoding="utf-8"))
        except Exception:
            pass

    alumnos = {}
    periodos = {}
    try:
        import hojas
        _, _, _, v, e, _ = hojas.snapshot(grupos)
        alumnos = {str(k): len(v) for k, v in e.items()}
        periodos = {str(k): v.get("periodo") for k, v in v.items()}
    except Exception:
        pass

    eventos = []
    try:
        eventos = CAL.obtener_pendientes(limite=1500)
    except Exception:
        pass

    return construir_pendientes(
        grupos, hoy, estados=estados, estados_control_escolar=school,
        estados_credenciales=credenciales, eventos_calendario=eventos,
        dias_inhabiles=festivos, alumnos_por_grupo=alumnos, periodos_sisae=periodos
    )

def _resumen_cursos(grupos, hoy):
    tipos = {"Extensión": [], "Repositorio": [], "Regular": []}
    por_tipo = {etiqueta: {"terminados": 0, "en_curso": 0, "por_iniciar": 0} for etiqueta in tipos}
    vigentes = por_iniciar = terminados = 0
    
    for grupo in grupos:
        inicio = date.fromisoformat(str(grupo["inicio"])[:10])
        fin = date.fromisoformat(str(grupo["fin"])[:10])
        if inicio <= hoy <= fin:
            vigentes += 1
            estado = "en_curso"
        elif inicio > hoy:
            por_iniciar += 1
            estado = "por_iniciar"
        else:
            terminados += 1
            estado = "terminados"

        tipo = str(grupo.get("tipo") or "").strip().casefold()
        etiqueta = (
            "Extensión" if tipo in ("extensión", "extension")
            else "Repositorio" if tipo == "repositorio"
            else "Regular" if tipo == "regular"
            else None
        )
        if etiqueta:
            tipos[etiqueta].append(grupo)
            por_tipo[etiqueta][estado] += 1

    return {"total": len(grupos), "vigentes": vigentes, "por_iniciar": por_iniciar, "terminados": terminados, "tipos": tipos, "por_tipo": por_tipo}

def _abrir_modulo(modulo):
    destinos = {"Preparar PEA": "Preparar PEA", "Mis PEA": "Mis PEA", "Seguimiento y MCE": "Seguimiento y MCE", "Control escolar": "Control escolar", "Acciones Móviles": "Acciones Móviles", "Mi Calendario": "Mi Calendario"}
    st.session_state["jump"] = destinos.get(modulo, "Pendientes")
    st.rerun()

def render(grupos, hoy, **kwargs):
    hoy = hoy if isinstance(hoy, date) else date.fromisoformat(str(hoy)[:10])
    resumen = _resumen_cursos(grupos, hoy)
    metricas = _metricas_sisae()
    
    # 1. BIENVENIDA Y RELOJ
    tokens = tema.variables()
    bienvenida = """<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:transparent} *{box-sizing:border-box}
.atrio-live-welcome{ width:100%;min-height:112px;display:flex;align-items:center; justify-content:space-between;gap:20px;padding:18px 24px; background:__HERO__;border:1px solid __BORDER__; border-left:6px solid __ACCENT__;border-radius:15px; box-shadow:__SHADOW__;color:__TEXT__; font-family:Inter,Arial,sans-serif }
.atrio-live-eyebrow{font-size:10px;font-weight:700;letter-spacing:1.5px; text-transform:uppercase;color:__MUTED__}
.atrio-live-welcome h1{margin:8px 0 2px;font-family:Georgia,serif; font-size:32px;line-height:1.15;font-weight:600;color:__TITLE__}
.atrio-live-welcome p{margin:0;font-size:13px;color:__TEXT__}
.atrio-live-clock{text-align:right;white-space:nowrap;min-width:125px}
.atrio-live-clock time{display:block;font-variant-numeric:tabular-nums; font-size:27px;font-weight:650;letter-spacing:1px;color:__TITLE__}
.atrio-live-clock span{display:block;margin-top:3px;font-size:9px; font-weight:700;letter-spacing:1.4px;color:__MUTED__}
</style></head><body>
<section class="atrio-live-welcome">
  <div><div class="atrio-live-eyebrow">Jefatura de Capacitación · CECATI N.º 31</div>
    <h1>__GREETING__, Esperanza.</h1><p>Tu gestión, bajo tu dirección.</p></div>
  <div class="atrio-live-clock" aria-label="Reloj de hora local"><time id="atrio-live-clock">--:--:--</time><span>HORA LOCAL</span></div>
</section>
<script>
(function(){ const node=document.getElementById("atrio-live-clock"); const formatter=new Intl.DateTimeFormat("es-MX",{ timeZone:"America/Mexico_City",hour:"2-digit",minute:"2-digit", second:"2-digit",hour12:false });
  function updateClock(){node.textContent=formatter.format(new Date());} updateClock(); window.setInterval(updateClock,1000); })();
</script></body></html>"""
    
    for marcador, valor in {"__HERO__": tokens["--atrio-hero-gradient"], "__BORDER__": tokens["--atrio-borde"], "__ACCENT__": tokens["--atrio-neon"], "__SHADOW__": tokens["--atrio-sombra"], "__TEXT__": tokens["--atrio-tinta"], "__TITLE__": tokens["--atrio-titulo"], "__MUTED__": tokens["--atrio-tenue"], "__GREETING__": html.escape(_saludo())}.items():
        bienvenida = bienvenida.replace(marcador, valor)
    st.components.v1.html(bienvenida, height=126, scrolling=False)

    # 2. CALENDARIO
    try:
        CAL.render_inicio_calendario(grupos, tareas=cargar_tareas(grupos, hoy))
    except Exception:
        pass

    # 3. PANORAMA (TARJETAS)
    st.markdown("## Panorama de capacitación")
    st.caption("Programación activa y corte SISAE. Los cursos terminados se cuentan por su fecha de término, no por el cierre de constancias.")
    
    inscripciones = f'{metricas["inscripciones"]:,}' if metricas.get("disponible") and metricas.get("inscripciones") is not None else "—"
    
    columnas = st.columns(5)
    columnas[0].metric("Programados", resumen["total"])
    columnas[1].metric("Terminados", resumen["terminados"])
    columnas[2].metric("En curso", resumen["vigentes"])
    columnas[3].metric("Por iniciar", resumen["por_iniciar"])
    columnas[4].metric("Total inscritos", inscripciones)
    st.caption(f'SISAE · {metricas.get("corte", "Sin corte cargado")}')

    # 4. AVANCE POR TIPO DE CURSO (BARRAS)
    st.markdown("### Avance por tipo de curso")
    colores = {"Extensión": "#C77D9E", "Repositorio": "#5B9188", "Regular": "#C39A50"}
    for etiqueta in ("Extensión", "Repositorio", "Regular"):
        total = len(resumen["tipos"][etiqueta])
        estados = resumen["por_tipo"][etiqueta]
        porcentaje = (estados["terminados"] / total) if total else 0
        color = colores[etiqueta]
        if total:
            ancho = porcentaje * 100
            st.markdown(f"**<span style='color:{color};'>●</span> {etiqueta}** ({total} cursos)", unsafe_allow_html=True)
            st.markdown(f"<div style='height:7px;margin:5px 0 15px;background:rgba(212,175,55,.16);border-radius:9px;'><div style='height:100%;border-radius:9px;background:{color};width:{ancho}%;'></div></div>", unsafe_allow_html=True)
            st.caption(f"Terminados: {estados['terminados']} | En curso: {estados['en_curso']} | Por iniciar: {estados['por_iniciar']} | {porcentaje:.0%} completado")
        else:
            st.markdown(f"**<span style='color:{color};'>●</span> {etiqueta}** (0 cursos) - Sin programar", unsafe_allow_html=True)
            st.caption("Sin cursos programados.")

    # 5. PRIORIDADES
    st.divider()
    st.markdown("## Prioridades de hoy")
    tareas = cargar_tareas(grupos, hoy)
    prioridades = prioridades_del_dia(tareas, hoy, limite=3)
    if not prioridades:
        st.markdown("**Sin prioridades inmediatas.**")
        st.caption("Los demás seguimientos siguen disponibles en Centro de Pendientes.")
    else:
        for indice, tarea in enumerate(prioridades, 1):
            with st.container(border=True):
                st.caption(f"PRIORIDAD {indice} · {tarea.get('estado', 'Pendiente').upper()} · {tarea.get('fecha', 'Sin fecha')}")
                st.markdown(f"**{tarea.get('curso', tarea.get('proceso', 'Actividad'))}**")
                st.write(tarea.get("motivo", ""))
                st.caption(f"Siguiente acción: {tarea.get('accion', '')}")
                if st.button(f"Ir a {tarea.get('modulo', 'Pendientes')} →", key=f"btn_prio_{indice}"):
                    _abrir_modulo(tarea.get('modulo', 'Pendientes'))
