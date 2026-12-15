"""
Puente de compatibilidad para Django ORM y migraciones.
Los modelos reales viven en `eventos/capa_datos/models.py` (Capa de Datos - Nodo 4).
"""
from eventos.capa_datos.models import Deporte, Evento, EventoParticipante, Participante

__all__ = ['Deporte', 'Participante', 'Evento', 'EventoParticipante']
