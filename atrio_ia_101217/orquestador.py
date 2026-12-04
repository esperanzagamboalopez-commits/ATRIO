"""Punto futuro de integración con Gemini; en esta fase sólo enruta localmente.

No existe transferencia a la nube. El prompt se mantiene listo, pero no se envía.
"""
from . import config
from .puente import responder_primero
from .prompts import SYSTEM_PROMPT


def responder(pregunta, contexto_atrio, memoria=None):
    return responder_primero(pregunta, contexto_atrio, memoria or {})


def estado():
    # Fase 3 (F3.5): el modo dice la verdad sobre el interruptor F3.3.
    libre = bool(config.GEMINI_EXTERNO_HABILITADO)
    return {'modo': 'consultor' if libre else 'local', 'solo_lectura': True,
            'gemini_activo': libre,
            'documento_institucional_cargado': bool(SYSTEM_PROMPT)}
