"""
Capa de Controladores (Nodo 2).

Responsabilidades (contrato CLAUDE.md / GEMINI.md):
- Recibe las peticiones HTTP, valida el formato con forms.py, llama ÚNICAMENTE
  a la Capa de Negocio (services) y renderiza los templates de la Capa de Presentación.
- Nunca usa repositories, Model.objects ni .save()/.delete() directamente.

Organización del archivo:
1. Acceso a la Capa de Negocio (punto único: si en el futuro el Nodo 3 se consume
   por HTTP, solo se cambia esta sección).
2. Controladores genéricos (lista, detalle, formulario, eliminar) con manejo de errores:
   - ValidationError de negocio  -> mensaje rojo en la misma pantalla.
   - Módulo aún no integrado     -> aviso y vuelta al inicio (no rompe el proyecto).
   - Base de datos caída         -> página 503 clara, sin traceback.
3. Controladores concretos por módulo.
4. Inscripciones, inicio y estado de los nodos.
"""
import json
import os
import socket
import urllib.error
import urllib.request
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import DatabaseError, connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template import TemplateDoesNotExist
from django.urls import reverse
from django.utils.html import escape
from django.views import View
from django.views.decorators.http import require_POST

from eventos.capa_controladores.forms import (
    ArbitroForm, CategoriaForm, DeporteForm, EquipoForm, EventoForm,
    InscripcionForm, ParticipanteForm, SedeForm, opciones,
)
from eventos.capa_negocio import services as _services


# =====================================================================
# 1. ACCESO A LA CAPA DE NEGOCIO (NODO 3)
# =====================================================================

DeporteService = _services.DeporteService
ParticipanteService = _services.ParticipanteService
EventoService = _services.EventoService

# Módulos nuevos: None hasta que el Nodo 3 los integre en main.
EquipoService = getattr(_services, 'EquipoService', None)
SedeService = getattr(_services, 'SedeService', None)
CategoriaService = getattr(_services, 'CategoriaService', None)
ArbitroService = getattr(_services, 'ArbitroService', None)

# URL del Nodo 3: siempre por variable de entorno, nunca una IP en el código.
NEGOCIO_URL = os.environ.get('NEGOCIO_URL', 'http://nodo_negocio:8001').rstrip('/')
NEGOCIO_TIMEOUT = float(os.environ.get('NEGOCIO_TIMEOUT', '3'))


class ModuloNoDisponible(Exception):
    """El service que necesita la vista aún no existe en la Capa de Negocio."""

    def __init__(self, nombre_servicio):
        super().__init__(
            f"El módulo '{nombre_servicio}' aún no está disponible en la capa de negocio (Nodo 3)."
        )


def servicio(nombre):
    """Devuelve el service por nombre (p. ej. 'SedeService') o lanza ModuloNoDisponible."""
    encontrado = globals().get(nombre)
    if encontrado is None:
        raise ModuloNoDisponible(nombre)
    return encontrado


def disponible(nombre):
    return globals().get(nombre) is not None


def texto_error(error):
    """Mensaje legible de un ValidationError (sin los corchetes de str(error))."""
    return ' '.join(error.messages) if hasattr(error, 'messages') else str(error)


def contar(resultado):
    """Cuenta un QuerySet o una lista (útil si el Nodo 3 llega a devolver listas)."""
    try:
        return resultado.count()
    except TypeError:
        return len(resultado)


# =====================================================================
# 2. MANEJO DE ERRORES Y CONTROLADORES GENÉRICOS
# =====================================================================

def _pagina_error(titulo, detalle, status):
    html = (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{t}</title>'
        '<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">'
        '</head><body class="container my-5"><div class="alert alert-danger">'
        '<h4 class="alert-heading">{t}</h4><p class="mb-0">{d}</p></div>'
        '<a class="btn btn-secondary" href="/">Volver al inicio</a></body></html>'
    ).format(t=escape(titulo), d=escape(detalle))
    return HttpResponse(html, status=status)


def _destino_bd():
    bd = settings.DATABASES['default']
    if 'sqlite' in bd.get('ENGINE', ''):
        return 'SQLite local'
    return f"{bd.get('HOST') or 'localhost'}:{bd.get('PORT') or '5432'}"


def manejar_errores(vista):
    """Convierte fallos de infraestructura en respuestas claras en lugar de un traceback."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        try:
            return vista(request, *args, **kwargs)
        except ModuloNoDisponible as exc:
            messages.warning(request, str(exc))
            if request.path == reverse('eventos:home'):
                return _pagina_error('Módulo no disponible', str(exc), 503)
            return redirect('eventos:home')
        except DatabaseError as exc:
            return _pagina_error(
                'Capa de datos no disponible',
                f'No se pudo conectar con la base de datos (Nodo 4) en {_destino_bd()}. Detalle: {exc}',
                503,
            )
        except TemplateDoesNotExist as exc:
            return _pagina_error(
                'Vista pendiente de integración',
                f"El template '{exc}' todavía no existe en la capa de presentación (Nodo 1).",
                501,
            )
    return envoltura


class ControladorBase(View):
    """Base de todos los controladores: service por nombre + manejo de errores."""
    servicio_nombre = ''          # p. ej. 'DeporteService'
    nombre_contexto = ''          # p. ej. 'deporte' (detalle) o 'deportes' (lista)
    template_name = ''
    url_lista = ''                # p. ej. 'eventos:lista_deportes'

    @classmethod
    def as_view(cls, **initkwargs):
        return manejar_errores(super().as_view(**initkwargs))

    @property
    def servicio(self):
        return servicio(self.servicio_nombre)

    def obtener_objeto(self, pk):
        return self.servicio.obtener_por_id(pk)

    def no_encontrado(self, request):
        """Renderiza el template con el objeto en None (el template muestra 'no encontrado')."""
        messages.error(request, 'El registro solicitado no existe.')
        return render(request, self.template_name, {self.nombre_contexto: None, 'object': None}, status=404)


class ListaControlador(ControladorBase):
    def get(self, request):
        return render(request, self.template_name, {self.nombre_contexto: self.servicio.obtener_todos()})


class DetalleControlador(ControladorBase):
    def contexto_extra(self, objeto):
        return {}

    def get(self, request, pk):
        objeto = self.obtener_objeto(pk)
        if objeto is None:
            return self.no_encontrado(request)
        contexto = {self.nombre_contexto: objeto, 'object': objeto}
        contexto.update(self.contexto_extra(objeto))
        return render(request, self.template_name, contexto)


class FormularioControlador(ControladorBase):
    """
    Crear (sin pk) y editar (con pk). Convierte cleaned_data en argumentos del service:
    - `renombrar`: campo del form -> argumento del service (p. ej. 'deporte' -> 'deporte_id').
    - `omitir_si_vacio`: argumentos que solo se envían si tienen valor, para no romper
      services que todavía no los aceptan.
    """
    form_class = None
    renombrar = {}
    omitir_si_vacio = ()
    nombre_entidad = 'Registro'

    def opciones_form(self):
        return {}

    def crear_form(self, data=None, initial=None):
        return self.form_class(data=data, initial=initial, **self.opciones_form())

    def valores_iniciales(self, objeto):
        iniciales = {}
        for campo in self.form_class.base_fields:
            atributo = self.renombrar.get(campo, campo)
            iniciales[campo] = getattr(objeto, atributo, None)
        return iniciales

    def argumentos_servicio(self, datos):
        argumentos = {self.renombrar.get(campo, campo): valor for campo, valor in datos.items()}
        for nombre in self.omitir_si_vacio:
            if argumentos.get(nombre) in (None, ''):
                argumentos.pop(nombre, None)
        return argumentos

    def responder(self, request, form, objeto, status=200):
        return render(request, self.template_name, {'form': form, 'object': objeto}, status=status)

    def get(self, request, pk=None):
        objeto = None
        if pk is not None:
            objeto = self.obtener_objeto(pk)
            if objeto is None:
                return self.no_encontrado(request)
        form = self.crear_form(initial=self.valores_iniciales(objeto) if objeto else None)
        return self.responder(request, form, objeto)

    def post(self, request, pk=None):
        objeto = None
        if pk is not None:
            objeto = self.obtener_objeto(pk)
            if objeto is None:
                return self.no_encontrado(request)
        form = self.crear_form(data=request.POST)
        if not form.is_valid():
            return self.responder(request, form, objeto)
        argumentos = self.argumentos_servicio(form.cleaned_data)
        try:
            if pk is None:
                self.servicio.crear(**argumentos)
                messages.success(request, f'{self.nombre_entidad} creado exitosamente.')
            else:
                self.servicio.actualizar(pk, **argumentos)
                messages.success(request, f'{self.nombre_entidad} actualizado exitosamente.')
        except ValidationError as exc:
            messages.error(request, texto_error(exc))
            return self.responder(request, form, objeto)
        return redirect(self.url_lista)


class EliminarControlador(ControladorBase):
    """GET muestra la confirmación; POST llama a Service.eliminar (aplica las reglas de negocio)."""
    nombre_entidad = 'Registro'

    def get(self, request, pk):
        objeto = self.obtener_objeto(pk)
        if objeto is None:
            return self.no_encontrado(request)
        return render(request, self.template_name, {'object': objeto, self.nombre_contexto: objeto})

    def post(self, request, pk):
        try:
            self.servicio.eliminar(pk)
            messages.success(request, f'{self.nombre_entidad} eliminado exitosamente.')
        except ValidationError as exc:
            messages.error(request, texto_error(exc))
        return redirect(self.url_lista)


def opciones_deportes():
    return opciones(DeporteService)


def opciones_si_disponible(nombre):
    """Opciones del select o None si el módulo aún no existe (el form oculta el campo)."""
    return opciones(servicio(nombre)) if disponible(nombre) else None


# =====================================================================
# 3. CONTROLADORES POR MÓDULO
# =====================================================================

# ---------- Deportes ----------

class _Deporte:
    servicio_nombre = 'DeporteService'
    url_lista = 'eventos:lista_deportes'
    nombre_entidad = 'Deporte'
    nombre_contexto = 'deporte'


class DeporteListView(_Deporte, ListaControlador):
    template_name = 'eventos/lista_deportes.html'
    nombre_contexto = 'deportes'


class DeporteDetailView(_Deporte, DetalleControlador):
    template_name = 'eventos/detalle_deporte.html'

    def contexto_extra(self, deporte):
        contexto = {'eventos': EventoService.obtener_por_deporte(deporte.pk)}
        if disponible('EquipoService'):
            contexto['equipos'] = EquipoService.obtener_por_deporte(deporte.pk)
        if disponible('ArbitroService'):
            contexto['arbitros'] = ArbitroService.obtener_por_deporte(deporte.pk)
        return contexto


class _DeporteForm(_Deporte, FormularioControlador):
    form_class = DeporteForm
    template_name = 'eventos/crear_deporte.html'


class DeporteCreateView(_DeporteForm):
    pass


class DeporteUpdateView(_DeporteForm):
    pass


class DeporteDeleteView(_Deporte, EliminarControlador):
    template_name = 'eventos/eliminar_deporte.html'


# ---------- Participantes ----------

class _Participante:
    servicio_nombre = 'ParticipanteService'
    url_lista = 'eventos:lista_participantes'
    nombre_entidad = 'Participante'
    nombre_contexto = 'participante'


class ParticipanteListView(_Participante, ListaControlador):
    template_name = 'eventos/lista_participantes.html'
    nombre_contexto = 'participantes'


class ParticipanteDetailView(_Participante, DetalleControlador):
    template_name = 'eventos/detalle_participante.html'

    def contexto_extra(self, participante):
        return {'eventos': participante.eventos.all()}


class _ParticipanteForm(_Participante, FormularioControlador):
    form_class = ParticipanteForm
    template_name = 'eventos/crear_participante.html'


class ParticipanteCreateView(_ParticipanteForm):
    pass


class ParticipanteUpdateView(_ParticipanteForm):
    pass


class ParticipanteDeleteView(_Participante, EliminarControlador):
    template_name = 'eventos/eliminar_participante.html'


# ---------- Eventos ----------

class _Evento:
    servicio_nombre = 'EventoService'
    url_lista = 'eventos:lista_eventos'
    nombre_entidad = 'Evento'
    nombre_contexto = 'evento'


class EventoListView(_Evento, ListaControlador):
    template_name = 'eventos/lista_eventos.html'
    nombre_contexto = 'eventos'


class EventoDetailView(_Evento, DetalleControlador):
    template_name = 'eventos/detalle_evento.html'

    def contexto_extra(self, evento):
        inscritos = evento.participantes.all()
        ids_inscritos = {p.pk for p in inscritos}
        disponibles = [(pk, texto) for pk, texto in opciones(ParticipanteService) if pk not in ids_inscritos]

        sede = getattr(evento, 'sede', None)
        total_inscritos = contar(inscritos)
        capacidad = sede.capacidad if sede else None
        return {
            'participantes': inscritos,
            'total_inscritos': total_inscritos,
            'todos_participantes': ParticipanteService.obtener_todos(),
            'form_inscripcion': InscripcionForm(participantes=disponibles),
            'sede': sede,
            'categoria': getattr(evento, 'categoria', None),
            'arbitro': getattr(evento, 'arbitro', None),
            'capacidad': capacidad,
            'cupo_disponible': max(capacidad - total_inscritos, 0) if capacidad is not None else None,
        }


class _EventoForm(_Evento, FormularioControlador):
    form_class = EventoForm
    template_name = 'eventos/crear_evento.html'
    renombrar = {'deporte': 'deporte_id', 'sede': 'sede_id', 'categoria': 'categoria_id', 'arbitro': 'arbitro_id'}
    omitir_si_vacio = ('sede_id', 'categoria_id', 'arbitro_id')

    def opciones_form(self):
        return {
            'deportes': opciones_deportes(),
            'sedes': opciones_si_disponible('SedeService'),
            'categorias': opciones_si_disponible('CategoriaService'),
            'arbitros': opciones_si_disponible('ArbitroService'),
        }


class EventoCreateView(_EventoForm):
    pass


class EventoUpdateView(_EventoForm):
    pass


class EventoDeleteView(_Evento, EliminarControlador):
    template_name = 'eventos/eliminar_evento.html'


# ---------- Equipos (Módulo 1) ----------

class _Equipo:
    servicio_nombre = 'EquipoService'
    url_lista = 'eventos:lista_equipos'
    nombre_entidad = 'Equipo'
    nombre_contexto = 'equipo'


class EquipoListView(_Equipo, ListaControlador):
    template_name = 'eventos/lista_equipos.html'
    nombre_contexto = 'equipos'


class EquipoDetailView(_Equipo, DetalleControlador):
    template_name = 'eventos/detalle_equipo.html'


class _EquipoForm(_Equipo, FormularioControlador):
    form_class = EquipoForm
    template_name = 'eventos/crear_equipo.html'
    renombrar = {'deporte': 'deporte_id'}

    def opciones_form(self):
        return {'deportes': opciones_deportes()}


class EquipoCreateView(_EquipoForm):
    pass


class EquipoUpdateView(_EquipoForm):
    pass


class EquipoDeleteView(_Equipo, EliminarControlador):
    template_name = 'eventos/eliminar_equipo.html'


# ---------- Sedes (Módulo 2) ----------

class _Sede:
    servicio_nombre = 'SedeService'
    url_lista = 'eventos:lista_sedes'
    nombre_entidad = 'Sede'
    nombre_contexto = 'sede'


class SedeListView(_Sede, ListaControlador):
    template_name = 'eventos/lista_sedes.html'
    nombre_contexto = 'sedes'


class SedeDetailView(_Sede, DetalleControlador):
    template_name = 'eventos/detalle_sede.html'

    def contexto_extra(self, sede):
        return {'eventos': sede.eventos.all()}


class _SedeForm(_Sede, FormularioControlador):
    form_class = SedeForm
    template_name = 'eventos/crear_sede.html'


class SedeCreateView(_SedeForm):
    pass


class SedeUpdateView(_SedeForm):
    pass


class SedeDeleteView(_Sede, EliminarControlador):
    template_name = 'eventos/eliminar_sede.html'


# ---------- Categorías (Módulo 3) ----------

class _Categoria:
    servicio_nombre = 'CategoriaService'
    url_lista = 'eventos:lista_categorias'
    nombre_entidad = 'Categoría'
    nombre_contexto = 'categoria'


class CategoriaListView(_Categoria, ListaControlador):
    template_name = 'eventos/lista_categorias.html'
    nombre_contexto = 'categorias'


class CategoriaDetailView(_Categoria, DetalleControlador):
    template_name = 'eventos/detalle_categoria.html'

    def contexto_extra(self, categoria):
        return {'eventos': categoria.eventos.all()}


class _CategoriaForm(_Categoria, FormularioControlador):
    form_class = CategoriaForm
    template_name = 'eventos/crear_categoria.html'


class CategoriaCreateView(_CategoriaForm):
    pass


class CategoriaUpdateView(_CategoriaForm):
    pass


class CategoriaDeleteView(_Categoria, EliminarControlador):
    template_name = 'eventos/eliminar_categoria.html'


# ---------- Árbitros (Módulo 4) ----------

class _Arbitro:
    servicio_nombre = 'ArbitroService'
    url_lista = 'eventos:lista_arbitros'
    nombre_entidad = 'Árbitro'
    nombre_contexto = 'arbitro'


class ArbitroListView(_Arbitro, ListaControlador):
    template_name = 'eventos/lista_arbitros.html'
    nombre_contexto = 'arbitros'


class ArbitroDetailView(_Arbitro, DetalleControlador):
    template_name = 'eventos/detalle_arbitro.html'

    def contexto_extra(self, arbitro):
        return {'eventos': arbitro.eventos.all()}


class _ArbitroForm(_Arbitro, FormularioControlador):
    form_class = ArbitroForm
    template_name = 'eventos/crear_arbitro.html'
    renombrar = {'deporte': 'deporte_id'}

    def opciones_form(self):
        return {'deportes': opciones_deportes()}


class ArbitroCreateView(_ArbitroForm):
    pass


class ArbitroUpdateView(_ArbitroForm):
    pass


class ArbitroDeleteView(_Arbitro, EliminarControlador):
    template_name = 'eventos/eliminar_arbitro.html'


# =====================================================================
# 4. INSCRIPCIONES (Módulo 5), INICIO Y ESTADO DE NODOS
# =====================================================================

@require_POST
@manejar_errores
def inscribir_participante(request, pk):
    """POST eventos/<pk>/inscribir/  -> EventoService.inscribir_participante"""
    form = InscripcionForm(data=request.POST, participantes=opciones(ParticipanteService))
    if not form.is_valid():
        messages.error(request, 'Seleccione un participante válido para inscribir.')
        return redirect('eventos:detalle_evento', pk=pk)
    try:
        EventoService.inscribir_participante(
            pk,
            form.cleaned_data['participante'],
            form.cleaned_data.get('numero_inscripcion') or None,
        )
        messages.success(request, 'Participante inscrito exitosamente.')
    except ValidationError as exc:
        messages.error(request, texto_error(exc))
    return redirect('eventos:detalle_evento', pk=pk)


@require_POST
@manejar_errores
def desinscribir_participante(request, pk, participante_id):
    """POST eventos/<pk>/desinscribir/<participante_id>/  -> EventoService.desinscribir_participante"""
    try:
        if EventoService.desinscribir_participante(pk, participante_id):
            messages.success(request, 'Participante desinscrito exitosamente.')
        else:
            messages.warning(request, 'El participante no estaba inscrito en este evento.')
    except ValidationError as exc:
        messages.error(request, texto_error(exc))
    return redirect('eventos:detalle_evento', pk=pk)


@manejar_errores
def home(request):
    """Inicio: totales de cada módulo y próximos eventos."""
    contexto = {
        'total_deportes': contar(DeporteService.obtener_todos()),
        'total_eventos': contar(EventoService.obtener_todos()),
        'total_participantes': contar(ParticipanteService.obtener_todos()),
        'eventos_futuros': EventoService.obtener_futuros()[:5],
    }
    for nombre_servicio, clave in (('EquipoService', 'total_equipos'), ('SedeService', 'total_sedes'),
                                   ('CategoriaService', 'total_categorias'), ('ArbitroService', 'total_arbitros')):
        if disponible(nombre_servicio):
            contexto[clave] = contar(servicio(nombre_servicio).obtener_todos())
    return render(request, 'eventos/home.html', contexto)


def _info_nodo_local():
    hostname = socket.gethostname()
    try:
        ip = socket.gethostbyname(hostname)
    except OSError:
        ip = 'desconocida'
    return {'hostname': hostname, 'ip': ip}


def _estado_nodo_negocio():
    """Consulta por red (HTTP) el endpoint /status del Nodo 3."""
    url = f'{NEGOCIO_URL}/status'
    try:
        with urllib.request.urlopen(url, timeout=NEGOCIO_TIMEOUT) as resp:
            return {'url': url, 'conectado': True, 'status': resp.status,
                    'respuesta': json.loads(resp.read().decode('utf-8') or '{}')}
    except urllib.error.HTTPError as exc:
        # El nodo respondió, pero con error (p. ej. 503 "esperando_bd")
        try:
            cuerpo = json.loads(exc.read().decode('utf-8') or '{}')
        except ValueError:
            cuerpo = {}
        return {'url': url, 'conectado': True, 'status': exc.code, 'respuesta': cuerpo}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {'url': url, 'conectado': False,
                'error': f'Capa de negocio no disponible en {NEGOCIO_URL}: {getattr(exc, "reason", exc)}'}


def _estado_base_datos():
    try:
        connection.ensure_connection()
        return {'destino': _destino_bd(), 'conectado': True}
    except DatabaseError as exc:
        return {'destino': _destino_bd(), 'conectado': False,
                'error': f'Capa de datos no disponible en {_destino_bd()}: {exc}'}


def estado_nodos(request):
    """GET /estado/ -> JSON con el estado del Nodo 2 y su conexión con los Nodos 3 y 4."""
    negocio = _estado_nodo_negocio()
    base_datos = _estado_base_datos()
    todo_ok = negocio['conectado'] and negocio.get('status') == 200 and base_datos['conectado']
    datos = {
        'nodo': 'nodo_controladores',
        'capa': 'Capa de Controladores (Nodo 2)',
        **_info_nodo_local(),
        'ip_cliente': request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR')),
        'estado': 'activo' if todo_ok else 'degradado',
        'nodo_negocio': negocio,
        'nodo_datos': base_datos,
        'modulos': {nombre: disponible(nombre) for nombre in (
            'EquipoService', 'SedeService', 'CategoriaService', 'ArbitroService')},
    }
    return JsonResponse(datos, status=200 if todo_ok else 503, json_dumps_params={'ensure_ascii': False})
