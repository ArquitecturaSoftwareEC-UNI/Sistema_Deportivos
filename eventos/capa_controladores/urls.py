from django.urls import path
from eventos.capa_controladores import views

app_name = 'eventos'


def crud(prefijo, singular, plural, lista, crear, detalle, editar, eliminar):
    """Las 5 rutas CRUD de un módulo con los nombres del contrato (lista_X, crear_X, ...)."""
    return [
        path(f'{prefijo}/', lista.as_view(), name=f'lista_{plural}'),
        path(f'{prefijo}/crear/', crear.as_view(), name=f'crear_{singular}'),
        path(f'{prefijo}/<int:pk>/', detalle.as_view(), name=f'detalle_{singular}'),
        path(f'{prefijo}/<int:pk>/editar/', editar.as_view(), name=f'editar_{singular}'),
        path(f'{prefijo}/<int:pk>/eliminar/', eliminar.as_view(), name=f'eliminar_{singular}'),
    ]


urlpatterns = [
    path('', views.home, name='home'),
    path('estado/', views.estado_nodos, name='estado_nodos'),

    *crud('deportes', 'deporte', 'deportes', views.DeporteListView, views.DeporteCreateView,
          views.DeporteDetailView, views.DeporteUpdateView, views.DeporteDeleteView),
    *crud('participantes', 'participante', 'participantes', views.ParticipanteListView,
          views.ParticipanteCreateView, views.ParticipanteDetailView, views.ParticipanteUpdateView,
          views.ParticipanteDeleteView),
    *crud('eventos', 'evento', 'eventos', views.EventoListView, views.EventoCreateView,
          views.EventoDetailView, views.EventoUpdateView, views.EventoDeleteView),

    # Módulo 5: Inscripciones
    path('eventos/<int:pk>/inscribir/', views.inscribir_participante, name='inscribir_participante'),
    path('eventos/<int:pk>/desinscribir/<int:participante_id>/', views.desinscribir_participante,
         name='desinscribir_participante'),

    # Módulos 1-4
    *crud('equipos', 'equipo', 'equipos', views.EquipoListView, views.EquipoCreateView,
          views.EquipoDetailView, views.EquipoUpdateView, views.EquipoDeleteView),
    *crud('sedes', 'sede', 'sedes', views.SedeListView, views.SedeCreateView,
          views.SedeDetailView, views.SedeUpdateView, views.SedeDeleteView),
    *crud('categorias', 'categoria', 'categorias', views.CategoriaListView, views.CategoriaCreateView,
          views.CategoriaDetailView, views.CategoriaUpdateView, views.CategoriaDeleteView),
    *crud('arbitros', 'arbitro', 'arbitros', views.ArbitroListView, views.ArbitroCreateView,
          views.ArbitroDetailView, views.ArbitroUpdateView, views.ArbitroDeleteView),
]
