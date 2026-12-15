"""
Puente de compatibilidad para Django ORM y migraciones.
Los modelos reales viven en `eventos/capa_datos/models.py` (Capa de Datos - Nodo 4).
"""
from eventos.capa_datos.models import (
    Arbitro, Categoria, Deporte, Equipo, Evento, EventoParticipante, Participante, Sede,
)

__all__ = [
    'Deporte', 'Participante', 'Evento', 'EventoParticipante',
    'Equipo', 'Sede', 'Categoria', 'Arbitro',
]
