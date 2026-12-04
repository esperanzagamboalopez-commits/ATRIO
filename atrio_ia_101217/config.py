"""Los valores de entorno se consultan en tiempo de ejecución."""
import os
from . import VERSION_ASISTENTE

ASSISTANT_VERSION = VERSION_ASISTENTE

def atrio_version():
    return os.getenv('ATRIO_VERSION', 'no determinada')

MODO_LECTURA = True
MODO_ESCRITURA = False
BUSQUEDA_WEB = False
PRIVACIDAD_ESTRICTA = True
# Fase 3 (F3.3): autorización expresa de la Jefa de Capacitación (04/12/2026).
# El consultor libre puede enviar a Gemini la pregunta y los fragmentos
# recuperados de las fuentes locales (sin datos personales). Solo lo lee
# atrio_ia_101217/consultor.py. Sin esta autorización, todo queda en local.
GEMINI_EXTERNO_HABILITADO = True
