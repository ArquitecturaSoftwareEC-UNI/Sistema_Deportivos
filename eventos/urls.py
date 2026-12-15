"""
Puente de enrutamiento para Django.
Las URLs reales viven en `eventos/capa_controladores/urls.py` (Capa de Controladores - Nodo 2).
"""
from eventos.capa_controladores.urls import app_name, urlpatterns

__all__ = ['app_name', 'urlpatterns']
