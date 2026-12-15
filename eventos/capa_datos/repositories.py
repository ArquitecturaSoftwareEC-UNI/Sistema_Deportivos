from typing import Optional
from django.db.models import QuerySet
from django.utils import timezone
from .models import (
    Arbitro,
    Categoria,
    Deporte,
    Equipo,
    Evento,
    EventoParticipante,
    Participante,
    Sede,
)


class DeporteRepository:
    """Repositorio para operaciones de acceso a datos de Deporte"""

    @staticmethod
    def get_all() -> QuerySet[Deporte]:
        """Obtener todos los deportes"""
        return Deporte.objects.all()

    @staticmethod
    def get_by_id(deporte_id: int) -> Optional[Deporte]:
        """Obtener un deporte por su ID"""
        try:
            return Deporte.objects.get(pk=deporte_id)
        except Deporte.DoesNotExist:
            return None

    @staticmethod
    def get_by_nombre(nombre: str) -> Optional[Deporte]:
        """Obtener un deporte por su nombre"""
        try:
            return Deporte.objects.get(nombre=nombre)
        except Deporte.DoesNotExist:
            return None

    @staticmethod
    def create(nombre: str, descripcion: str = None) -> Deporte:
        """Crear un nuevo deporte"""
        return Deporte.objects.create(nombre=nombre, descripcion=descripcion)

    @staticmethod
    def update(deporte: Deporte, nombre: str = None, descripcion: str = None) -> Deporte:
        """Actualizar un deporte existente"""
        if nombre:
            deporte.nombre = nombre
        if descripcion is not None:
            deporte.descripcion = descripcion
        deporte.save()
        return deporte

    @staticmethod
    def delete(deporte_id: int) -> bool:
        """Eliminar un deporte por su ID"""
        try:
            deporte = Deporte.objects.get(pk=deporte_id)
            deporte.delete()
            return True
        except Deporte.DoesNotExist:
            return False


class ParticipanteRepository:
    """Repositorio para operaciones de acceso a datos de Participante"""

    @staticmethod
    def get_all() -> QuerySet[Participante]:
        """Obtener todos los participantes"""
        return Participante.objects.all()

    @staticmethod
    def get_by_id(participante_id: int) -> Optional[Participante]:
        """Obtener un participante por su ID"""
        try:
            return Participante.objects.get(pk=participante_id)
        except Participante.DoesNotExist:
            return None

    @staticmethod
    def get_by_email(email: str) -> Optional[Participante]:
        """Obtener un participante por su email"""
        try:
            return Participante.objects.get(email=email)
        except Participante.DoesNotExist:
            return None

    @staticmethod
    def create(nombre: str, apellido: str, email: str, telefono: str = None) -> Participante:
        """Crear un nuevo participante"""
        return Participante.objects.create(
            nombre=nombre,
            apellido=apellido,
            email=email,
            telefono=telefono
        )

    @staticmethod
    def update(participante: Participante, nombre: str = None, apellido: str = None,
               email: str = None, telefono: str = None) -> Participante:
        """Actualizar un participante existente"""
        if nombre:
            participante.nombre = nombre
        if apellido:
            participante.apellido = apellido
        if email:
            participante.email = email
        if telefono is not None:
            participante.telefono = telefono
        participante.save()
        return participante

    @staticmethod
    def delete(participante_id: int) -> bool:
        """Eliminar un participante por su ID"""
        try:
            participante = Participante.objects.get(pk=participante_id)
            participante.delete()
            return True
        except Participante.DoesNotExist:
            return False


class EventoRepository:
    """Repositorio para operaciones de acceso a datos de Evento"""

    @staticmethod
    def get_all() -> QuerySet[Evento]:
        """Obtener todos los eventos"""
        return Evento.objects.select_related(
            'deporte', 'sede', 'categoria', 'arbitro'
        ).prefetch_related('participantes').all()

    @staticmethod
    def get_by_id(evento_id: int) -> Optional[Evento]:
        """Obtener un evento por su ID"""
        try:
            return Evento.objects.select_related(
                'deporte', 'sede', 'categoria', 'arbitro'
            ).prefetch_related('participantes').get(pk=evento_id)
        except Evento.DoesNotExist:
            return None

    @staticmethod
    def get_by_deporte(deporte_id: int) -> QuerySet[Evento]:
        """Obtener eventos filtrados por deporte"""
        return Evento.objects.filter(deporte_id=deporte_id).select_related('deporte')

    @staticmethod
    def get_futuros() -> QuerySet[Evento]:
        """Obtener eventos futuros"""
        return Evento.objects.filter(fecha__gte=timezone.now()).select_related('deporte')

    @staticmethod
    def get_pasados() -> QuerySet[Evento]:
        """Obtener eventos pasados"""
        return Evento.objects.filter(fecha__lt=timezone.now()).select_related('deporte')

    @staticmethod
    def create(nombre: str, deporte_id: int, fecha, lugar: str, descripcion: str = None,
               sede_id: int = None, categoria_id: int = None, arbitro_id: int = None) -> Evento:
        """Crear un nuevo evento"""
        return Evento.objects.create(
            nombre=nombre,
            deporte_id=deporte_id,
            fecha=fecha,
            lugar=lugar,
            descripcion=descripcion,
            sede_id=sede_id,
            categoria_id=categoria_id,
            arbitro_id=arbitro_id
        )

    @staticmethod
    def update(evento: Evento, nombre: str = None, deporte_id: int = None,
               fecha=None, lugar: str = None, descripcion: str = None,
               sede_id: int = None, categoria_id: int = None, arbitro_id: int = None) -> Evento:
        """Actualizar un evento existente"""
        if nombre:
            evento.nombre = nombre
        if deporte_id:
            evento.deporte_id = deporte_id
        if fecha:
            evento.fecha = fecha
        if lugar:
            evento.lugar = lugar
        if descripcion is not None:
            evento.descripcion = descripcion
        if sede_id is not None:
            evento.sede_id = sede_id
        if categoria_id is not None:
            evento.categoria_id = categoria_id
        if arbitro_id is not None:
            evento.arbitro_id = arbitro_id
        evento.save()
        return evento

    @staticmethod
    def delete(evento_id: int) -> bool:
        """Eliminar un evento por su ID"""
        try:
            evento = Evento.objects.get(pk=evento_id)
            evento.delete()
            return True
        except Evento.DoesNotExist:
            return False

    @staticmethod
    def get_inscripciones(evento_id: int) -> QuerySet[EventoParticipante]:
        """Obtener las inscripciones de un evento"""
        return EventoParticipante.objects.filter(evento_id=evento_id).select_related('participante')

    @staticmethod
    def contar_inscripciones(evento_id: int) -> int:
        """Contar las inscripciones de un evento"""
        return EventoParticipante.objects.filter(evento_id=evento_id).count()

    @staticmethod
    def agregar_participante(evento_id: int, participante_id: int, numero_inscripcion: str = None) -> EventoParticipante:
        """Agregar un participante a un evento"""
        evento = Evento.objects.get(pk=evento_id)
        participante = Participante.objects.get(pk=participante_id)
        return EventoParticipante.objects.create(
            evento=evento,
            participante=participante,
            numero_inscripcion=numero_inscripcion
        )

    @staticmethod
    def remover_participante(evento_id: int, participante_id: int) -> bool:
        """Remover un participante de un evento"""
        try:
            inscripcion = EventoParticipante.objects.get(evento_id=evento_id, participante_id=participante_id)
            inscripcion.delete()
            return True
        except EventoParticipante.DoesNotExist:
            return False


class EquipoRepository:
    """Repositorio para operaciones de acceso a datos de Equipo"""

    @staticmethod
    def get_all() -> QuerySet[Equipo]:
        """Obtener todos los registros"""
        return Equipo.objects.select_related('deporte').all()

    @staticmethod
    def get_by_id(equipo_id: int) -> Optional[Equipo]:
        """Obtener un registro por su ID"""
        return Equipo.objects.select_related('deporte').filter(pk=equipo_id).first()

    @staticmethod
    def get_by_nombre(nombre: str) -> Optional[Equipo]:
        """Filtrar por nombre"""
        return Equipo.objects.select_related('deporte').filter(nombre=nombre).first()

    @staticmethod
    def get_by_deporte(deporte_id: int) -> QuerySet[Equipo]:
        """Filtrar por deporte"""
        return Equipo.objects.select_related('deporte').filter(deporte_id=deporte_id)

    @staticmethod
    def create(nombre: str, deporte_id: int, ciudad: str, fecha_fundacion=None) -> Equipo:
        """Crear un nuevo registro"""
        return Equipo.objects.create(
            nombre=nombre,
            deporte_id=deporte_id,
            ciudad=ciudad,
            fecha_fundacion=fecha_fundacion
        )

    @staticmethod
    def update(equipo: Equipo, nombre=None, deporte_id=None, ciudad=None, fecha_fundacion=None) -> Equipo:
        """Actualizar solo los campos recibidos (distintos de None)"""
        cambios = dict(nombre=nombre, deporte_id=deporte_id, ciudad=ciudad, fecha_fundacion=fecha_fundacion)
        for campo, valor in cambios.items():
            if valor is not None:
                setattr(equipo, campo, valor)
        equipo.save()
        return equipo

    @staticmethod
    def delete(equipo_id: int) -> bool:
        """Eliminar un registro por su ID"""
        borrados, _ = Equipo.objects.filter(pk=equipo_id).delete()
        return borrados > 0


class SedeRepository:
    """Repositorio para operaciones de acceso a datos de Sede"""

    @staticmethod
    def get_all() -> QuerySet[Sede]:
        """Obtener todos los registros"""
        return Sede.objects.all()

    @staticmethod
    def get_by_id(sede_id: int) -> Optional[Sede]:
        """Obtener un registro por su ID"""
        return Sede.objects.filter(pk=sede_id).first()

    @staticmethod
    def get_by_nombre(nombre: str) -> Optional[Sede]:
        """Filtrar por nombre"""
        return Sede.objects.filter(nombre=nombre).first()

    @staticmethod
    def get_disponibles() -> QuerySet[Sede]:
        """Obtener los registros disponibles"""
        return Sede.objects.filter(disponible=True)

    @staticmethod
    def create(nombre: str, direccion: str, ciudad: str, capacidad: int = 100, disponible: bool = True) -> Sede:
        """Crear un nuevo registro"""
        return Sede.objects.create(
            nombre=nombre,
            direccion=direccion,
            ciudad=ciudad,
            capacidad=capacidad,
            disponible=disponible
        )

    @staticmethod
    def update(sede: Sede, nombre=None, direccion=None, ciudad=None, capacidad=None, disponible=None) -> Sede:
        """Actualizar solo los campos recibidos (distintos de None)"""
        cambios = dict(nombre=nombre, direccion=direccion, ciudad=ciudad, capacidad=capacidad, disponible=disponible)
        for campo, valor in cambios.items():
            if valor is not None:
                setattr(sede, campo, valor)
        sede.save()
        return sede

    @staticmethod
    def delete(sede_id: int) -> bool:
        """Eliminar un registro por su ID"""
        borrados, _ = Sede.objects.filter(pk=sede_id).delete()
        return borrados > 0


class CategoriaRepository:
    """Repositorio para operaciones de acceso a datos de Categoria"""

    @staticmethod
    def get_all() -> QuerySet[Categoria]:
        """Obtener todos los registros"""
        return Categoria.objects.all()

    @staticmethod
    def get_by_id(categoria_id: int) -> Optional[Categoria]:
        """Obtener un registro por su ID"""
        return Categoria.objects.filter(pk=categoria_id).first()

    @staticmethod
    def get_by_nombre(nombre: str) -> Optional[Categoria]:
        """Filtrar por nombre"""
        return Categoria.objects.filter(nombre=nombre).first()

    @staticmethod
    def create(nombre: str, descripcion: str = None, edad_minima: int = None, edad_maxima: int = None) -> Categoria:
        """Crear un nuevo registro"""
        return Categoria.objects.create(
            nombre=nombre,
            descripcion=descripcion,
            edad_minima=edad_minima,
            edad_maxima=edad_maxima
        )

    @staticmethod
    def update(categoria: Categoria, nombre=None, descripcion=None, edad_minima=None, edad_maxima=None) -> Categoria:
        """Actualizar solo los campos recibidos (distintos de None)"""
        cambios = dict(nombre=nombre, descripcion=descripcion, edad_minima=edad_minima, edad_maxima=edad_maxima)
        for campo, valor in cambios.items():
            if valor is not None:
                setattr(categoria, campo, valor)
        categoria.save()
        return categoria

    @staticmethod
    def delete(categoria_id: int) -> bool:
        """Eliminar un registro por su ID"""
        borrados, _ = Categoria.objects.filter(pk=categoria_id).delete()
        return borrados > 0


class ArbitroRepository:
    """Repositorio para operaciones de acceso a datos de Arbitro"""

    @staticmethod
    def get_all() -> QuerySet[Arbitro]:
        """Obtener todos los registros"""
        return Arbitro.objects.select_related('deporte').all()

    @staticmethod
    def get_by_id(arbitro_id: int) -> Optional[Arbitro]:
        """Obtener un registro por su ID"""
        return Arbitro.objects.select_related('deporte').filter(pk=arbitro_id).first()

    @staticmethod
    def get_by_email(email: str) -> Optional[Arbitro]:
        """Filtrar por email"""
        return Arbitro.objects.select_related('deporte').filter(email=email).first()

    @staticmethod
    def get_by_licencia(licencia: str) -> Optional[Arbitro]:
        """Filtrar por licencia"""
        return Arbitro.objects.select_related('deporte').filter(licencia=licencia).first()

    @staticmethod
    def get_by_deporte(deporte_id: int) -> QuerySet[Arbitro]:
        """Filtrar por deporte"""
        return Arbitro.objects.select_related('deporte').filter(deporte_id=deporte_id)

    @staticmethod
    def create(nombre: str, apellido: str, email: str, licencia: str, deporte_id: int) -> Arbitro:
        """Crear un nuevo registro"""
        return Arbitro.objects.create(
            nombre=nombre,
            apellido=apellido,
            email=email,
            licencia=licencia,
            deporte_id=deporte_id
        )

    @staticmethod
    def update(arbitro: Arbitro, nombre=None, apellido=None, email=None, licencia=None, deporte_id=None) -> Arbitro:
        """Actualizar solo los campos recibidos (distintos de None)"""
        cambios = dict(nombre=nombre, apellido=apellido, email=email, licencia=licencia, deporte_id=deporte_id)
        for campo, valor in cambios.items():
            if valor is not None:
                setattr(arbitro, campo, valor)
        arbitro.save()
        return arbitro

    @staticmethod
    def delete(arbitro_id: int) -> bool:
        """Eliminar un registro por su ID"""
        borrados, _ = Arbitro.objects.filter(pk=arbitro_id).delete()
        return borrados > 0
