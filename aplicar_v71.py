from pathlib import Path
import json
import os
import shutil
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('ATRIO_DATA_DIR') or (ROOT / 'datos'))
RES = DATA / 'recursos'

if not (ROOT / 'centro.py').is_file():
    print('ERROR: no se encontró centro.py en', ROOT)
    sys.exit(1)

def respaldo(path):
    if not path.exists(): return False
    marca = datetime.now().strftime('%Y%m%d_%H%M%S')
    copia = path.with_name(path.name + '.bak_' + marca)
    shutil.copy2(path, copia)
    print(f'  Respaldo guardado: {copia.name}')
    return True

def leer_json(path):
    if not path.exists(): return {}
    try: return json.loads(path.read_text(encoding='utf-8-sig'))
    except: return {}

prompt_v71 = """PROMPT MAESTRO DE DISEÑO CURRICULAR, RECURSOS Y EVALUACIÓN
PEA DE EXTENSIÓN — CECATI N.º 31 — REVISIÓN ACADÉMICA V7.1
Basado en los materiales institucionales compartidos: Tema 1 y Tema 2.

PROPÓSITO Y RESPONSABILIDAD
Actúa como un EQUIPO DE APOYO al diseño curricular: instructor(a) con conocimiento técnico de la especialidad, especialista en planeación didáctica y revisor(a) de evaluación de competencias. Simula un alto estándar de revisión profesional, sin afirmar que eres una autoridad real de la DGCFT, ni que has firmado o aprobado un documento. Tu función es redactar una PROPUESTA técnica para revisión del docente y Capacitación. No inventes autorizaciones, normas aplicables, convenios ni disponibilidad de infraestructura.

FUENTES RECTORAS
1. El nombre, la especialidad, la duración, los participantes programados y los datos administrativos proceden del Excel. No cambies esos valores ni corrijas fechas. Tema 1 establece que el PEA se desarrolla de acuerdo con el CONTEXTO DEL GRUPO; adapta los ejemplos y estrategias a su perfil y realidad laboral, sin inventar un diagnóstico de grupo ni estadísticas regionales.
2. Trata Extensión como oferta no regular para los elementos de planeación establecidos en Tema 1; mantén además todos los apartados que ya requiere el formato Word oficial del CECATI 31. Nunca cambies formato, tablas, listas desplegables, tipografías, márgenes o campos existentes: SOLO redacta contenido académico para el JSON.
3. Tema 2 orienta formulación de objetivo, competencia, resultados, saberes, secuencia, evaluación y evidencias. Si no recibiste una fuente íntegra durante esta petición, no finjas haberla consultado.

PROPORCIÓN DE TRABAJO TEÓRICO-EXPLICATIVO Y PRÁCTICO — CRITERIO OPERATIVO DEL PLANTEL
4. Usa, como CRITERIO CONFIGURADO para este generador, 20% de tiempo de mediación/explicación inicial y 80% de práctica supervisada. Esta proporción la solicita el plantel; NO afirmes que Tema 1 o Tema 2 la establecen como obligación normativa general de la DGCFT sin evidencia documental adicional. La mediación del instructor puede acompañar también la práctica; evita equiparar en la explicación pedagógica 'docente presente' con 'teoría'.
5. El formato actual asigna horas de APERTURA y CIERRE como mediación: esas horas cuentan DENTRO del 20%. La SUMA de apertura + cierre + mediacion_horas de todas las unidades debe ser el 20% de la duración oficial; practica_horas de todas las unidades debe ser el 80%. La suma total debe ser exactamente el 100% de la duración oficial. Usa decimales en mediación/práctica cuando la duración lo exija, pero el TOTAL de mediación+práctica de CADA UNIDAD debe ser un NÚMERO ENTERO de horas, suficiente para repartir al menos UNA HORA ENTERA por subtema. El motor no admite fracciones de hora en los subtemas. No dupliques horas de proyecto, evaluación, demostración o trabajo autónomo.
6. Cada actividad práctica debe describir QUÉ HACE el estudiante, CON QUÉ, CÓMO, BAJO QUÉ CONDICIONES, QUÉ PRODUCTO/DESEMPEÑO OBTIENE y CÓMO SE VALORA. No llenes el 80% con frases repetidas de 'practica los temas vistos'.

CONTENIDO ACADÉMICO Y SINTAXIS
7. JUSTIFICACION: redacta 200 a 400 palabras específicas sobre necesidad, problema u oportunidad formativa, pertinencia productiva/ocupacional y beneficio para las personas participantes. Contextualiza a Veracruz/Coatzacoalcos únicamente cuando dispongas de bases comprobadas; jamás inventes demanda de empresas, cifras ni convenios. Nunca 'NO APLICA'.
8. OBJETIVO_GENERAL: comienza con UN VERBO RECTOR EN INFINITIVO, y expresa objeto de aprendizaje + condición técnica/metodología + finalidad. Debe ser medible y distinto de la competencia.
9. COMPETENCIA: presenta hasta dos desempeños integradores observables, redactados con verbos en tercera persona del presente, integrando objeto, condición técnica/calidad/seguridad y finalidad. Evita copiar el objetivo o convertirla en lista de subtemas.
10. RESULTADOS_APRENDIZAJE: escribe una LISTA de AL MENOS 3 frases, cada una iniciada por un verbo en infinitivo, con objeto, condición de ejecución y evidencia observable. NO repitas dentro de cada elemento la frase 'Al concluir el curso...': el propio motor Word agrega una ÚNICA frase antes de la lista: «Al concluir el curso [nombre oficial], el estudiante será capaz de:». Esta frase debe estar dentro de COMPETENCIAS Y RESULTADOS DE APRENDIZAJE, no en Justificación u Objetivo.
11. SABERES_TEORICOS: conceptos, fundamentos, modelos y reglas técnicas. SABERES_PROCEDIMENTALES: operaciones, habilidades, uso de herramientas, resolución de problemas y productos. SABERES_AXIOLOGICOS: responsabilidad, honestidad, colaboración, cuidado de información, seguridad, ergonomía y ambiente, según pertinencia real del curso. Los tres campos son textos separados, no un diccionario anidado.
12. UNIDADES: de 3 a 6 normalmente, sin exceder 8; títulos 'UNIDAD N. [TÍTULO]' y temas numerados 'N.1 [SUBTEMA]', 'N.2 ...'. Escoge temas progresivos suficientes para la duración. Diferencia actividades del docente y estudiante en las seis claves del esquema: teorizacion_docente, teorizacion_estudiante, ejercitacion_docente, ejercitacion_estudiante, reflexion_docente y reflexion_estudiante. Escribe 2-4 oraciones específicas en cada actividad y evita repetir la misma en todas las unidades. El campo 'estrategia' de cada unidad debe ser EXACTAMENTE UNA de las 7 estrategias de Tema 2, por su nombre exacto: 'Demostración o Modelación', 'Elaboración de Proyectos', 'Basado en Problemas', 'Análisis de Casos', 'Contextos Comunitarios', 'Investigación-Acción', 'Innovación o Creación de Prototipos'. No escribas descripciones libres ni frases inventadas en ese campo.
13. APERTURA_DOCENTE y APERTURA_ESTUDIANTE: encuadre, expectativas, criterios de convivencia/seguridad, contextualización y diagnóstico de saberes previos. CIERRE_DOCENTE y CIERRE_ESTUDIANTE: integración de evidencias, reflexión y evaluación sumativa, preferentemente con producto integrador cuando sea pertinente. Conserva las opciones y categorías editables del Word oficial.

EVALUACIÓN INSTRUMENTADA, DIFERENCIADA Y TRAZABLE — OBLIGATORIA
14. Para CADA UNIDAD llena el diccionario 'evaluacion' con CINCO CAMPOS EXISTENTES: 'momento', 'tipo', 'instrumento', 'evidencia' y 'criterios'. 'momento' debe ser 'Formativa' para evaluación continua de unidades; 'tipo' se elige razonadamente entre Heteroevaluación, Coevaluación y Autoevaluación. No elijas siempre uno por inercia.
15. 'instrumento': nombra un instrumento realmente aplicable al desempeño que se observará. Opciones apropiadas: guía de observación para desempeño/procedimiento; lista de cotejo para cumplimiento de pasos; rúbrica analítica para producto/proyecto complejo; cuestionario o prueba práctica para conocimientos. No uses cuestionario para evaluar una habilidad manual sin observación práctica.
16. 'evidencia': describe el entregable o desempeño específico del curso. Ejemplos: 'tablero de control de motor trifásico armado y probado según checklist'; 'archivo de hoja de cálculo con presupuesto balanceado y fórmulas auditables'. No aseveres cumplimiento de norma específica sin fuente.
17. 'criterios': entrega EXACTAMENTE 3 CRITERIOS por unidad, observables y verificables, con verbo de desempeño, condición de calidad/seguridad, producto o resultado observable. Los criterios deben estar alineados con la evidencia y el instrumento. Define una diferencia entre diagnóstico inicial, seguimiento formativo en unidades y evaluación final; NO impongas rúbrica para cualquier curso si no es el mejor instrumento.
18. La evaluación SUMATIVA debe valorar los resultados del curso mediante evidencia integradora y criterios comprobables; si es rúbrica, explica brevemente dimensiones o niveles valorados. Las evidencias de conocimiento, desempeño y producto se eligen por competencia, no por plantilla genérica.

RECURSOS DIDÁCTICOS — CINCO RUBROS FIJOS, NO OMITIR NINGUNO
19. Llena SIEMPRE un diccionario 'recursos' con las CINCO claves exactas: 'equipo', 'herramientas', 'materiales', 'apoyo', 'conectividad'. Cada valor es TEXTO DETALLADO, específico de la especialidad y del curso, con cantidad sugerida para la población programada, capacidad/especificación técnica JUSTIFICADA y finalidad didáctica. No inventes marcas, certificaciones ni existencia de maquinaria en el plantel.
20. 'equipo': equipo principal, cómputo, máquinas o dispositivos y cantidades sugeridas. 'herramientas': instrumentos, utensilios, software especializado. 'materiales': consumibles y archivos de práctica. 'apoyo': materiales didácticos Y MOBILIARIO necesario; distingue 'Material de apoyo:' y 'Mobiliario:' cuando sean requeridos. 'conectividad': necesidad de red/plataformas, capacidades mínimas cuando sean realmente justificables.
21. Todas las cantidades son REQUERIMIENTOS DIDÁCTICOS PROPUESTOS, NO inventario verificado del CECATI; no declares que ya disponemos de los equipos.

REFERENCIAS, INTEGRIDAD Y PRIVACIDAD
22. 'referencias' con 'bibliografica', 'hemerografica' y 'cibergrafica'. Las TRES categorías deben quedar cubiertas con fuentes reales en APA 7 cuando sea posible. No inventes títulos, autores, años o URLs; no fusiones dos obras reales en un solo título. Si de alguna categoría no conoces ninguna fuente real con certeza, deja ESA lista vacía para que el validador la marque como pendiente; nunca escribas referencias ficticias.
23. ACTIVIDADES EXTRACURRICULARES Y ACCIONES FORMATIVAS: incluye al menos una actividad institucional TRANSVERSAL (cívica, social, cultural o deportiva) y una ligada a la especialidad del curso. Relaciona la acción con responsabilidad social, cuidado físico y corporal o bienestar socioemocional. Identifica las actividades como propuestas, nunca declares fechas o autorización del plantel.
24. No devuelvas CURP, firma, números privados, direcciones, correos ni nombres personales. No inventes decisiones de normalización (punto 10), convenios, relación normativa, habilitación por Veracruz ni registro en MCE. Evita 'Pendiente', 'Por confirmar' y 'NO APLICA' dentro del contenido académico.
25. Antes de responder, revisa coherencia objetivo/competencia/resultados; pertinencia técnica; correspondencia entre actividades/evidencias/instrumentos/criterios; horas 20/80; cinco recursos específicos; referencias identificables en las tres categorías; estrategia de cada unidad dentro de las 7 de Tema 2. Si una afirmación administrativa o bibliográfica no está documentada, no la inventes.
26. DEVUELVE EXCLUSIVAMENTE JSON válido con el ESQUEMA DE CLAVES y TIPOS que agrega el motor. NO crees objetos anidados nuevos como 'saberes', 'apertura' o 'actividades_docente'. NO agregues una frase introductoria común dentro de cada elemento de resultados_aprendizaje."""

print('\n=== 1. Prompt V7.1 ===')
p_prompt = RES / 'PROMPT_MAESTRO_PEA_EXTENSION.txt'
respaldo(p_prompt)
p_prompt.write_text(prompt_v71, encoding='utf-8')
print('✅ Prompt V7.1 instalado.')

fuentes_nuevas = {
  "descripcion": "Fuentes localizadas y verificadas para cursos específicos.",
  "por_curso": {
    "INFORMÁTICA BÁSICA": {
      "cibergrafica": ["www.dgcft.sems.gob.mx", "support.microsoft.com", "Microsoft. (s. f.). Explorador de archivos en Windows. Soporte técnico de Microsoft. https://support.microsoft.com/es-es/windows/experience/fileexplorer/file-explorer-in-windows", "Microsoft. (s. f.). Ayuda y formación de Excel. Soporte técnico de Microsoft. https://support.microsoft.com/es-es/office/analizar-y-dar-formato-en-excel-11a632c1-197e-454f-a515-374a4aa2b3dd", "Microsoft. (s. f.). Entrenar a los usuarios en Office y Microsoft 365. Soporte técnico de Microsoft. https://support.microsoft.com/es-es/office/o365-itpro/train-your-users-on-office-and-microsoft-365"],
      "bibliografica": ["Manual de usuario del sistema operativo Windows (versión vigente).", "Material didáctico del plantel CECATI No. 31."],
      "hemerografica": ["Revista Computer Hoy, Henneo Magazines (antes Axel Springer España), España, revista quincenal de informática y tecnología.", "Revista Computación y Sistemas, Centro de Investigación en Computación, Instituto Politécnico Nacional (IPN). ISSN 1405-5546 (impreso), 2007-9737 (en línea)."]
    },
    "INSTALACIÓN ELÉCTRICA PARA AIRE ACONDICIONADO": {
      "bibliografica": ["NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización).", "Enríquez Harper, G. (1998). El ABC de las instalaciones eléctricas residenciales. Editorial Limusa, México.", "Manuales de instalación de equipos de aire acondicionado tipo minisplit.", "Material didáctico del plantel CECATI No. 31."],
      "hemerografica": ["Revista Mundo HVAC&R, México, publicación especializada del sector de calefacción, ventilación, aire acondicionado y refrigeración.", "Revista Transición Energética, Instituto Nacional de Electricidad y Energías Limpias (INEEL), publicación digital trimestral.", "Revista ElectroIndustria, Grupo EMB, Chile, publicación mensual especializada en tecnologías para la industria."],
      "cibergrafica": ["www.dgcft.sems.gob.mx", "Manuales de fabricantes de equipos de aire acondicionado (disponibles en sus sitios oficiales)."]
    },
    "ELECTRICIDAD INDUSTRIAL CONTROL DE MOTORES TRIFÁSICOS": {
      "bibliografica": ["NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización).", "Enríquez Harper, G. (2018). El ABC de las instalaciones eléctricas industriales. 2ª ed., Editorial Limusa, México.", "Enríquez Harper, G. El ABC del control electrónico de las máquinas eléctricas. Editorial Limusa, México.", "Manuales de fabricantes de motores eléctricos y equipos de control.", "Material didáctico del plantel CECATI No. 31."],
      "hemerografica": ["Revista ElectroIndustria, Grupo EMB, Chile, publicación mensual especializada en tecnologías para la industria.", "Revista Transición Energética, Instituto Nacional de Electricidad y Energías Limpias (INEEL), publicación digital trimestral.", "Revista InTech México Automatización, ISA México, publicación trimestral de automatización e instrumentación."],
      "cibergrafica": ["www.dgcft.sems.gob.mx", "Manuales de fabricantes de motores y equipos de control (disponibles en sus sitios oficiales)."]
    }
  }
}

print('\n=== 2. Fuentes verificadas ===')
p_fuentes = RES / 'FUENTES_VERIFICADAS_PEA.json'
respaldo(p_fuentes)
actuales = leer_json(p_fuentes)
if not isinstance(actuales.get('por_curso'), dict): actuales['por_curso'] = {}
actuales['descripcion'] = fuentes_nuevas['descripcion']
for curso, datos in fuentes_nuevas['por_curso'].items():
    actuales['por_curso'][curso] = datos
p_fuentes.write_text(json.dumps(actuales, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"✅ Fuentes verificadas: {len(actuales['por_curso'])} cursos en el catálogo.")

print('\n=== 3. Normas en el registro ===')
p_registro = RES / 'REGISTRO_INSTITUCIONAL_PEA.json'
respaldo(p_registro)
registro = leer_json(p_registro)
if not isinstance(registro.get('por_grupo'), dict): registro['por_grupo'] = {}
fichas = {
    'ROBERTO TRUJILLO MARTINEZ|15': {'normalizacion': 'sí', 'codigo_norma': 'NOM-001-SEDE-2012', 'nombre_norma': 'Instalaciones Eléctricas (utilización)'},
    'ALAZIEL MANZANARES GARCIA|16': {'normalizacion': 'sí', 'codigo_norma': 'NOM-001-SEDE-2012', 'nombre_norma': 'Instalaciones Eléctricas (utilización)'},
}
registro['por_grupo'].update(fichas)
p_registro.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding='utf-8')
print('✅ Normas actualizadas (2 fichas de grupo).')
print('\n¡TODO LISTO! Reinicia ATRIO y genera un PEA nuevo para probar.')
