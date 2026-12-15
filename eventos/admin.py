from django.contrib import admin
from eventos.capa_datos.models import (
    Arbitro, Categoria, Deporte, Equipo, Evento, EventoParticipante, Participante, Sede,
)


@admin.register(Deporte)
class DeporteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'fecha_creacion')
    list_filter = ('fecha_creacion',)
    search_fields = ('nombre', 'descripcion')
    ordering = ('nombre',)


@admin.register(Participante)
class ParticipanteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'apellido', 'email', 'telefono', 'fecha_creacion')
    list_filter = ('fecha_creacion',)
    search_fields = ('nombre', 'apellido', 'email')
    ordering = ('apellido', 'nombre')


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'deporte', 'fecha', 'lugar', 'sede', 'categoria', 'arbitro')
    list_filter = ('deporte', 'sede', 'categoria', 'fecha', 'fecha_creacion')
    search_fields = ('nombre', 'lugar', 'descripcion')
    ordering = ('-fecha',)
    filter_horizontal = ('participantes',)
    date_hierarchy = 'fecha'


@admin.register(EventoParticipante)
class EventoParticipanteAdmin(admin.ModelAdmin):
    list_display = ('id', 'evento', 'participante', 'fecha_inscripcion', 'numero_inscripcion', 'estado')
    list_filter = ('fecha_inscripcion', 'evento')
    search_fields = ('evento__nombre', 'participante__nombre', 'participante__apellido', 'numero_inscripcion')
    ordering = ('-fecha_inscripcion',)


@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'deporte', 'ciudad', 'fecha_fundacion', 'fecha_creacion')
    list_filter = ('deporte', 'ciudad')
    search_fields = ('nombre', 'ciudad')
    ordering = ('nombre',)


@admin.register(Sede)
class SedeAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'ciudad', 'capacidad', 'disponible', 'fecha_creacion')
    list_filter = ('disponible', 'ciudad')
    search_fields = ('nombre', 'direccion', 'ciudad')
    ordering = ('nombre',)


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'edad_minima', 'edad_maxima', 'fecha_creacion')
    search_fields = ('nombre', 'descripcion')
    ordering = ('nombre',)


@admin.register(Arbitro)
class ArbitroAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'apellido', 'email', 'licencia', 'deporte', 'fecha_creacion')
    list_filter = ('deporte',)
    search_fields = ('nombre', 'apellido', 'email', 'licencia')
    ordering = ('apellido', 'nombre')
