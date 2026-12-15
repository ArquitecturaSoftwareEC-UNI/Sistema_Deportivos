from typing import Optional
from django.core.exceptions import ValidationError
from django.utils import timezone
from eventos.capa_datos import repositories as data_repos
from eventos.capa_datos.models import Deporte, Evento, Participante
from eventos.capa_datos.repositories import (
    DeporteRepository,
    EventoRepository,
    ParticipanteRepository,
)

# Repositorios del contrato compartido que implementa Nodo 4 (capa_datos).
# Se resuelven dinámicamente para permitir pruebas y despliegue de Nodo 3
# incluso antes del merge de feat/nodo4-datos, y se enlazan automáticamente al integrarse.
EquipoRepository = getattr(data_repos, 'EquipoRepository', None)
SedeRepository = getattr(data_repos, 'SedeRepository', None)
CategoriaRepository = getattr(data_repos, 'CategoriaRepository', None)
ArbitroRepository = getattr(data_repos, 'ArbitroRepository', None)


def _require_repo(repo, nombre: str):
    """Garantiza que el repositorio del Nodo 4 esté disponible."""
    if repo is None:
        repo = getattr(data_repos, nombre, None)
    if repo is None:
        raise RuntimeError(
            f"{nombre} aún no está disponible en eventos.capa_datos.repositories (pendiente merge de Nodo 4)."
        )
    return repo


def _validar_email_basico(email: str) -> str:
    """Normaliza y valida el formato básico de un correo electrónico."""
    email_limpio = email.strip().lower()
    if '@' not in email_limpio or '.' not in email_limpio.split('@')[-1]:
        raise ValidationError("El email no tiene un formato válido")
    return email_limpio


# ==================== SERVICIO DE DEPORTES ====================

class DeporteService:
    """Servicio con lógica de negocio para Deporte"""

    @staticmethod
    def obtener_todos():
        """Obtener todos los deportes"""
        return DeporteRepository.get_all()

    @staticmethod
    def obtener_por_id(deporte_id: int) -> Optional[Deporte]:
        """Obtener un deporte por su ID"""
        return DeporteRepository.get_by_id(deporte_id)

    @staticmethod
    def crear(nombre: str, descripcion: str = None) -> Deporte:
        """Crear un nuevo deporte con validaciones de negocio"""
        if not nombre or not nombre.strip():
            raise ValidationError("El nombre del deporte es obligatorio")

        nombre_limpio = nombre.strip()
        deporte_existente = DeporteRepository.get_by_nombre(nombre_limpio)
        if deporte_existente:
            raise ValidationError(f"Ya existe un deporte con el nombre '{nombre_limpio}'")

        return DeporteRepository.create(nombre=nombre_limpio, descripcion=descripcion)

    @staticmethod
    def actualizar(deporte_id: int, nombre: str = None, descripcion: str = None) -> Deporte:
        """Actualizar un deporte existente con validaciones"""
        deporte = DeporteRepository.get_by_id(deporte_id)
        if not deporte:
            raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        if nombre is not None:
            nombre_limpio = nombre.strip()
            if not nombre_limpio:
                raise ValidationError("El nombre del deporte no puede estar vacío")

            deporte_existente = DeporteRepository.get_by_nombre(nombre_limpio)
            if deporte_existente and deporte_existente.id != deporte_id:
                raise ValidationError(f"Ya existe otro deporte con el nombre '{nombre_limpio}'")
            nombre = nombre_limpio

        return DeporteRepository.update(deporte, nombre=nombre, descripcion=descripcion)

    @staticmethod
    def eliminar(deporte_id: int) -> bool:
        """Eliminar un deporte con validaciones de negocio"""
        deporte = DeporteRepository.get_by_id(deporte_id)
        if not deporte:
            raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        eventos = EventoRepository.get_by_deporte(deporte_id)
        if eventos.exists():
            raise ValidationError(
                f"No se puede eliminar el deporte '{deporte.nombre}' porque tiene eventos asociados"
            )

        return DeporteRepository.delete(deporte_id)


# ==================== SERVICIO DE PARTICIPANTES ====================

class ParticipanteService:
    """Servicio con lógica de negocio para Participante"""

    @staticmethod
    def obtener_todos():
        """Obtener todos los participantes"""
        return ParticipanteRepository.get_all()

    @staticmethod
    def obtener_por_id(participante_id: int) -> Optional[Participante]:
        """Obtener un participante por su ID"""
        return ParticipanteRepository.get_by_id(participante_id)

    @staticmethod
    def crear(nombre: str, apellido: str, email: str, telefono: str = None) -> Participante:
        """Crear un nuevo participante con validaciones de negocio"""
        if not nombre or not nombre.strip():
            raise ValidationError("El nombre es obligatorio")
        if not apellido or not apellido.strip():
            raise ValidationError("El apellido es obligatorio")
        if not email or not email.strip():
            raise ValidationError("El email es obligatorio")

        email_limpio = _validar_email_basico(email)

        participante_existente = ParticipanteRepository.get_by_email(email_limpio)
        if participante_existente:
            raise ValidationError(f"Ya existe un participante con el email '{email_limpio}'")

        return ParticipanteRepository.create(
            nombre=nombre.strip(),
            apellido=apellido.strip(),
            email=email_limpio,
            telefono=telefono.strip() if telefono else None
        )

    @staticmethod
    def actualizar(participante_id: int, nombre: str = None, apellido: str = None,
                   email: str = None, telefono: str = None) -> Participante:
        """Actualizar un participante existente con validaciones"""
        participante = ParticipanteRepository.get_by_id(participante_id)
        if not participante:
            raise ValidationError(f"No se encontró el participante con ID {participante_id}")

        if nombre is not None:
            nombre_limpio = nombre.strip()
            if not nombre_limpio:
                raise ValidationError("El nombre no puede estar vacío")
            nombre = nombre_limpio

        if apellido is not None:
            apellido_limpio = apellido.strip()
            if not apellido_limpio:
                raise ValidationError("El apellido no puede estar vacío")
            apellido = apellido_limpio

        if email is not None:
            if not email.strip():
                raise ValidationError("El email no puede estar vacío")
            email_limpio = _validar_email_basico(email)

            participante_existente = ParticipanteRepository.get_by_email(email_limpio)
            if participante_existente and participante_existente.id != participante_id:
                raise ValidationError(f"Ya existe otro participante con el email '{email_limpio}'")
            email = email_limpio

        return ParticipanteRepository.update(
            participante,
            nombre=nombre,
            apellido=apellido,
            email=email,
            telefono=telefono.strip() if telefono else None
        )

    @staticmethod
    def eliminar(participante_id: int) -> bool:
        """Eliminar un participante con validaciones de negocio"""
        participante = ParticipanteRepository.get_by_id(participante_id)
        if not participante:
            raise ValidationError(f"No se encontró el participante con ID {participante_id}")

        return ParticipanteRepository.delete(participante_id)


# ==================== SERVICIO DE EQUIPOS / CLUBES ====================

class EquipoService:
    """Servicio con lógica de negocio para Equipo / Club"""

    @staticmethod
    def obtener_todos():
        """Obtener todos los equipos"""
        repo = _require_repo(EquipoRepository, 'EquipoRepository')
        return repo.get_all()

    @staticmethod
    def obtener_por_id(equipo_id: int):
        """Obtener un equipo por su ID"""
        repo = _require_repo(EquipoRepository, 'EquipoRepository')
        return repo.get_by_id(equipo_id)

    @staticmethod
    def obtener_por_deporte(deporte_id: int):
        """Obtener equipos filtrados por deporte"""
        repo = _require_repo(EquipoRepository, 'EquipoRepository')
        return repo.get_by_deporte(deporte_id)

    @staticmethod
    def crear(nombre: str, deporte_id: int, ciudad: str, fecha_fundacion=None):
        """Crear un nuevo equipo con validaciones de negocio"""
        repo = _require_repo(EquipoRepository, 'EquipoRepository')

        if not nombre or not nombre.strip():
            raise ValidationError("El nombre del equipo es obligatorio")
        if not ciudad or not ciudad.strip():
            raise ValidationError("La ciudad del equipo es obligatoria")

        deporte = DeporteRepository.get_by_id(deporte_id)
        if not deporte:
            raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        nombre_limpio = nombre.strip()
        if repo.get_by_nombre(nombre_limpio):
            raise ValidationError(f"Ya existe un equipo con el nombre '{nombre_limpio}'")

        if fecha_fundacion and fecha_fundacion > timezone.now().date():
            raise ValidationError("La fecha de fundación no puede ser en el futuro")

        return repo.create(
            nombre=nombre_limpio,
            deporte_id=deporte_id,
            ciudad=ciudad.strip(),
            fecha_fundacion=fecha_fundacion
        )

    @staticmethod
    def actualizar(equipo_id: int, nombre: str = None, deporte_id: int = None,
                   ciudad: str = None, fecha_fundacion=None):
        """Actualizar un equipo existente con validaciones"""
        repo = _require_repo(EquipoRepository, 'EquipoRepository')

        equipo = repo.get_by_id(equipo_id)
        if not equipo:
            raise ValidationError(f"No se encontró el equipo con ID {equipo_id}")

        if nombre is not None:
            nombre_limpio = nombre.strip()
            if not nombre_limpio:
                raise ValidationError("El nombre del equipo no puede estar vacío")
            equipo_existente = repo.get_by_nombre(nombre_limpio)
            if equipo_existente and equipo_existente.id != equipo_id:
                raise ValidationError(f"Ya existe otro equipo con el nombre '{nombre_limpio}'")
            nombre = nombre_limpio

        if ciudad is not None:
            ciudad_limpia = ciudad.strip()
            if not ciudad_limpia:
                raise ValidationError("La ciudad del equipo no puede estar vacía")
            ciudad = ciudad_limpia

        if deporte_id is not None:
            deporte = DeporteRepository.get_by_id(deporte_id)
            if not deporte:
                raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        if fecha_fundacion and fecha_fundacion > timezone.now().date():
            raise ValidationError("La fecha de fundación no puede ser en el futuro")

        return repo.update(
            equipo,
            nombre=nombre,
            deporte_id=deporte_id,
            ciudad=ciudad,
            fecha_fundacion=fecha_fundacion
        )

    @staticmethod
    def eliminar(equipo_id: int) -> bool:
        """Eliminar un equipo con validaciones de negocio"""
        repo = _require_repo(EquipoRepository, 'EquipoRepository')

        equipo = repo.get_by_id(equipo_id)
        if not equipo:
            raise ValidationError(f"No se encontró el equipo con ID {equipo_id}")

        return repo.delete(equipo_id)


# ==================== SERVICIO DE SEDES / ESCENARIOS ====================

class SedeService:
    """Servicio con lógica de negocio para Sede / Escenario Deportivo"""

    @staticmethod
    def obtener_todos():
        """Obtener todas las sedes"""
        repo = _require_repo(SedeRepository, 'SedeRepository')
        return repo.get_all()

    @staticmethod
    def obtener_por_id(sede_id: int):
        """Obtener una sede por su ID"""
        repo = _require_repo(SedeRepository, 'SedeRepository')
        return repo.get_by_id(sede_id)

    @staticmethod
    def obtener_disponibles():
        """Obtener únicamente las sedes disponibles"""
        repo = _require_repo(SedeRepository, 'SedeRepository')
        return repo.get_disponibles()

    @staticmethod
    def crear(nombre: str, direccion: str, ciudad: str, capacidad: int = 100, disponible: bool = True):
        """Crear una nueva sede con validaciones de negocio"""
        repo = _require_repo(SedeRepository, 'SedeRepository')

        if not nombre or not nombre.strip():
            raise ValidationError("El nombre de la sede es obligatorio")
        if not direccion or not direccion.strip():
            raise ValidationError("La dirección de la sede es obligatoria")
        if not ciudad or not ciudad.strip():
            raise ValidationError("La ciudad de la sede es obligatoria")

        if capacidad is None or capacidad <= 0:
            raise ValidationError("La capacidad de la sede debe ser mayor a 0")

        nombre_limpio = nombre.strip()
        if repo.get_by_nombre(nombre_limpio):
            raise ValidationError(f"Ya existe una sede con el nombre '{nombre_limpio}'")

        return repo.create(
            nombre=nombre_limpio,
            direccion=direccion.strip(),
            ciudad=ciudad.strip(),
            capacidad=capacidad,
            disponible=disponible
        )

    @staticmethod
    def actualizar(sede_id: int, nombre: str = None, direccion: str = None,
                   ciudad: str = None, capacidad: int = None, disponible: bool = None):
        """Actualizar una sede existente con validaciones"""
        repo = _require_repo(SedeRepository, 'SedeRepository')

        sede = repo.get_by_id(sede_id)
        if not sede:
            raise ValidationError(f"No se encontró la sede con ID {sede_id}")

        if nombre is not None:
            nombre_limpio = nombre.strip()
            if not nombre_limpio:
                raise ValidationError("El nombre de la sede no puede estar vacío")
            sede_existente = repo.get_by_nombre(nombre_limpio)
            if sede_existente and sede_existente.id != sede_id:
                raise ValidationError(f"Ya existe otra sede con el nombre '{nombre_limpio}'")
            nombre = nombre_limpio

        if direccion is not None:
            direccion_limpia = direccion.strip()
            if not direccion_limpia:
                raise ValidationError("La dirección de la sede no puede estar vacía")
            direccion = direccion_limpia

        if ciudad is not None:
            ciudad_limpia = ciudad.strip()
            if not ciudad_limpia:
                raise ValidationError("La ciudad de la sede no puede estar vacía")
            ciudad = ciudad_limpia

        if capacidad is not None and capacidad <= 0:
            raise ValidationError("La capacidad de la sede debe ser mayor a 0")

        return repo.update(
            sede,
            nombre=nombre,
            direccion=direccion,
            ciudad=ciudad,
            capacidad=capacidad,
            disponible=disponible
        )

    @staticmethod
    def eliminar(sede_id: int) -> bool:
        """Eliminar una sede si no tiene eventos asociados"""
        repo = _require_repo(SedeRepository, 'SedeRepository')

        sede = repo.get_by_id(sede_id)
        if not sede:
            raise ValidationError(f"No se encontró la sede con ID {sede_id}")

        if hasattr(sede, 'eventos') and sede.eventos.exists():
            raise ValidationError(
                f"No se puede eliminar la sede '{sede.nombre}' porque tiene eventos asociados"
            )

        return repo.delete(sede_id)


# ==================== SERVICIO DE CATEGORÍAS ====================

class CategoriaService:
    """Servicio con lógica de negocio para Categoría por Evento"""

    @staticmethod
    def obtener_todos():
        """Obtener todas las categorías"""
        repo = _require_repo(CategoriaRepository, 'CategoriaRepository')
        return repo.get_all()

    @staticmethod
    def obtener_por_id(categoria_id: int):
        """Obtener una categoría por su ID"""
        repo = _require_repo(CategoriaRepository, 'CategoriaRepository')
        return repo.get_by_id(categoria_id)

    @staticmethod
    def _validar_rango_edades(edad_minima, edad_maxima):
        if edad_minima is not None and edad_minima < 0:
            raise ValidationError("La edad mínima no puede ser negativa")
        if edad_maxima is not None and edad_maxima < 0:
            raise ValidationError("La edad máxima no puede ser negativa")
        if edad_minima is not None and edad_maxima is not None and edad_minima > edad_maxima:
            raise ValidationError("La edad mínima no puede ser mayor que la edad máxima")

    @staticmethod
    def crear(nombre: str, descripcion: str = None, edad_minima: int = None, edad_maxima: int = None):
        """Crear una nueva categoría con validaciones de negocio"""
        repo = _require_repo(CategoriaRepository, 'CategoriaRepository')

        if not nombre or not nombre.strip():
            raise ValidationError("El nombre de la categoría es obligatorio")

        CategoriaService._validar_rango_edades(edad_minima, edad_maxima)

        nombre_limpio = nombre.strip()
        if repo.get_by_nombre(nombre_limpio):
            raise ValidationError(f"Ya existe una categoría con el nombre '{nombre_limpio}'")

        return repo.create(
            nombre=nombre_limpio,
            descripcion=descripcion,
            edad_minima=edad_minima,
            edad_maxima=edad_maxima
        )

    @staticmethod
    def actualizar(categoria_id: int, nombre: str = None, descripcion: str = None,
                   edad_minima: int = None, edad_maxima: int = None):
        """Actualizar una categoría existente con validaciones"""
        repo = _require_repo(CategoriaRepository, 'CategoriaRepository')

        categoria = repo.get_by_id(categoria_id)
        if not categoria:
            raise ValidationError(f"No se encontró la categoría con ID {categoria_id}")

        if nombre is not None:
            nombre_limpio = nombre.strip()
            if not nombre_limpio:
                raise ValidationError("El nombre de la categoría no puede estar vacío")
            categoria_existente = repo.get_by_nombre(nombre_limpio)
            if categoria_existente and categoria_existente.id != categoria_id:
                raise ValidationError(f"Ya existe otra categoría con el nombre '{nombre_limpio}'")
            nombre = nombre_limpio

        nueva_min = edad_minima if edad_minima is not None else getattr(categoria, 'edad_minima', None)
        nueva_max = edad_maxima if edad_maxima is not None else getattr(categoria, 'edad_maxima', None)
        CategoriaService._validar_rango_edades(nueva_min, nueva_max)

        return repo.update(
            categoria,
            nombre=nombre,
            descripcion=descripcion,
            edad_minima=edad_minima,
            edad_maxima=edad_maxima
        )

    @staticmethod
    def eliminar(categoria_id: int) -> bool:
        """Eliminar una categoría si no tiene eventos asociados"""
        repo = _require_repo(CategoriaRepository, 'CategoriaRepository')

        categoria = repo.get_by_id(categoria_id)
        if not categoria:
            raise ValidationError(f"No se encontró la categoría con ID {categoria_id}")

        if hasattr(categoria, 'eventos') and categoria.eventos.exists():
            raise ValidationError(
                f"No se puede eliminar la categoría '{categoria.nombre}' porque tiene eventos asociados"
            )

        return repo.delete(categoria_id)


# ==================== SERVICIO DE ÁRBITROS / JUECES ====================

class ArbitroService:
    """Servicio con lógica de negocio para Árbitro / Juez"""

    @staticmethod
    def obtener_todos():
        """Obtener todos los árbitros"""
        repo = _require_repo(ArbitroRepository, 'ArbitroRepository')
        return repo.get_all()

    @staticmethod
    def obtener_por_id(arbitro_id: int):
        """Obtener un árbitro por su ID"""
        repo = _require_repo(ArbitroRepository, 'ArbitroRepository')
        return repo.get_by_id(arbitro_id)

    @staticmethod
    def obtener_por_deporte(deporte_id: int):
        """Obtener árbitros filtrados por deporte"""
        repo = _require_repo(ArbitroRepository, 'ArbitroRepository')
        return repo.get_by_deporte(deporte_id)

    @staticmethod
    def crear(nombre: str, apellido: str, email: str, licencia: str, deporte_id: int):
        """Crear un nuevo árbitro con validaciones de negocio"""
        repo = _require_repo(ArbitroRepository, 'ArbitroRepository')

        if not nombre or not nombre.strip():
            raise ValidationError("El nombre del árbitro es obligatorio")
        if not apellido or not apellido.strip():
            raise ValidationError("El apellido del árbitro es obligatorio")
        if not email or not email.strip():
            raise ValidationError("El email del árbitro es obligatorio")
        if not licencia or not licencia.strip():
            raise ValidationError("La licencia del árbitro es obligatoria")

        email_limpio = _validar_email_basico(email)
        licencia_limpia = licencia.strip().upper()

        if repo.get_by_email(email_limpio):
            raise ValidationError(f"Ya existe un árbitro con el email '{email_limpio}'")
        if repo.get_by_licencia(licencia_limpia):
            raise ValidationError(f"Ya existe un árbitro con la licencia '{licencia_limpia}'")

        deporte = DeporteRepository.get_by_id(deporte_id)
        if not deporte:
            raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        return repo.create(
            nombre=nombre.strip(),
            apellido=apellido.strip(),
            email=email_limpio,
            licencia=licencia_limpia,
            deporte_id=deporte_id
        )

    @staticmethod
    def actualizar(arbitro_id: int, nombre: str = None, apellido: str = None,
                   email: str = None, licencia: str = None, deporte_id: int = None):
        """Actualizar un árbitro existente con validaciones"""
        repo = _require_repo(ArbitroRepository, 'ArbitroRepository')

        arbitro = repo.get_by_id(arbitro_id)
        if not arbitro:
            raise ValidationError(f"No se encontró el árbitro con ID {arbitro_id}")

        if nombre is not None:
            nombre_limpio = nombre.strip()
            if not nombre_limpio:
                raise ValidationError("El nombre del árbitro no puede estar vacío")
            nombre = nombre_limpio

        if apellido is not None:
            apellido_limpio = apellido.strip()
            if not apellido_limpio:
                raise ValidationError("El apellido del árbitro no puede estar vacío")
            apellido = apellido_limpio

        if email is not None:
            if not email.strip():
                raise ValidationError("El email del árbitro no puede estar vacío")
            email_limpio = _validar_email_basico(email)
            arbitro_existente = repo.get_by_email(email_limpio)
            if arbitro_existente and arbitro_existente.id != arbitro_id:
                raise ValidationError(f"Ya existe otro árbitro con el email '{email_limpio}'")
            email = email_limpio

        if licencia is not None:
            licencia_limpia = licencia.strip().upper()
            if not licencia_limpia:
                raise ValidationError("La licencia del árbitro no puede estar vacía")
            arbitro_existente = repo.get_by_licencia(licencia_limpia)
            if arbitro_existente and arbitro_existente.id != arbitro_id:
                raise ValidationError(f"Ya existe otro árbitro con la licencia '{licencia_limpia}'")
            licencia = licencia_limpia

        if deporte_id is not None:
            deporte = DeporteRepository.get_by_id(deporte_id)
            if not deporte:
                raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        return repo.update(
            arbitro,
            nombre=nombre,
            apellido=apellido,
            email=email,
            licencia=licencia,
            deporte_id=deporte_id
        )

    @staticmethod
    def eliminar(arbitro_id: int) -> bool:
        """Eliminar un árbitro si no tiene eventos asignados"""
        repo = _require_repo(ArbitroRepository, 'ArbitroRepository')

        arbitro = repo.get_by_id(arbitro_id)
        if not arbitro:
            raise ValidationError(f"No se encontró el árbitro con ID {arbitro_id}")

        if hasattr(arbitro, 'eventos') and arbitro.eventos.exists():
            raise ValidationError(
                f"No se puede eliminar al árbitro '{arbitro.nombre} {arbitro.apellido}' porque tiene eventos asignados"
            )

        return repo.delete(arbitro_id)


# ==================== SERVICIO DE EVENTOS E INSCRIPCIONES ====================

class EventoService:
    """Servicio con lógica de negocio para Evento e Inscripciones"""

    @staticmethod
    def obtener_todos():
        """Obtener todos los eventos"""
        return EventoRepository.get_all()

    @staticmethod
    def obtener_por_id(evento_id: int) -> Optional[Evento]:
        """Obtener un evento por su ID"""
        return EventoRepository.get_by_id(evento_id)

    @staticmethod
    def obtener_futuros():
        """Obtener eventos futuros"""
        return EventoRepository.get_futuros()

    @staticmethod
    def obtener_pasados():
        """Obtener eventos pasados"""
        return EventoRepository.get_pasados()

    @staticmethod
    def obtener_por_deporte(deporte_id: int):
        """Obtener eventos filtrados por deporte"""
        return EventoRepository.get_by_deporte(deporte_id)

    @staticmethod
    def _validar_relaciones_opcionales(deporte_id: int, sede_id=None, categoria_id=None, arbitro_id=None):
        """Valida sede, categoría y árbitro si se envían en la creación/actualización."""
        if sede_id is not None:
            sede_repo = _require_repo(SedeRepository, 'SedeRepository')
            sede = sede_repo.get_by_id(sede_id)
            if not sede:
                raise ValidationError(f"No se encontró la sede con ID {sede_id}")
            if not getattr(sede, 'disponible', True):
                raise ValidationError(f"La sede '{sede.nombre}' no está disponible actualmente")

        if categoria_id is not None:
            cat_repo = _require_repo(CategoriaRepository, 'CategoriaRepository')
            categoria = cat_repo.get_by_id(categoria_id)
            if not categoria:
                raise ValidationError(f"No se encontró la categoría con ID {categoria_id}")

        if arbitro_id is not None:
            arb_repo = _require_repo(ArbitroRepository, 'ArbitroRepository')
            arbitro = arb_repo.get_by_id(arbitro_id)
            if not arbitro:
                raise ValidationError(f"No se encontró el árbitro con ID {arbitro_id}")
            arbitro_deporte_id = getattr(arbitro, 'deporte_id', None)
            if deporte_id is not None and arbitro_deporte_id is not None and arbitro_deporte_id != deporte_id:
                raise ValidationError("El árbitro asignado debe pertenecer al mismo deporte del evento")

    @staticmethod
    def crear(nombre: str, deporte_id: int, fecha, lugar: str, descripcion: str = None,
              sede_id: int = None, categoria_id: int = None, arbitro_id: int = None) -> Evento:
        """Crear un nuevo evento con validaciones de negocio"""
        if not nombre or not nombre.strip():
            raise ValidationError("El nombre del evento es obligatorio")
        if not lugar or not lugar.strip():
            raise ValidationError("El lugar del evento es obligatorio")

        deporte = DeporteRepository.get_by_id(deporte_id)
        if not deporte:
            raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        if fecha and fecha < timezone.now():
            raise ValidationError("No se pueden crear eventos en el pasado")

        EventoService._validar_relaciones_opcionales(
            deporte_id=deporte_id,
            sede_id=sede_id,
            categoria_id=categoria_id,
            arbitro_id=arbitro_id,
        )

        kwargs = {
            'nombre': nombre.strip(),
            'deporte_id': deporte_id,
            'fecha': fecha,
            'lugar': lugar.strip(),
            'descripcion': descripcion,
        }
        if sede_id is not None:
            kwargs['sede_id'] = sede_id
        if categoria_id is not None:
            kwargs['categoria_id'] = categoria_id
        if arbitro_id is not None:
            kwargs['arbitro_id'] = arbitro_id

        return EventoRepository.create(**kwargs)

    @staticmethod
    def actualizar(evento_id: int, nombre: str = None, deporte_id: int = None,
                   fecha=None, lugar: str = None, descripcion: str = None,
                   sede_id: int = None, categoria_id: int = None, arbitro_id: int = None) -> Evento:
        """Actualizar un evento existente con validaciones"""
        evento = EventoRepository.get_by_id(evento_id)
        if not evento:
            raise ValidationError(f"No se encontró el evento con ID {evento_id}")

        if nombre is not None:
            nombre_limpio = nombre.strip()
            if not nombre_limpio:
                raise ValidationError("El nombre del evento no puede estar vacío")
            nombre = nombre_limpio

        if lugar is not None:
            lugar_limpio = lugar.strip()
            if not lugar_limpio:
                raise ValidationError("El lugar del evento no puede estar vacío")
            lugar = lugar_limpio

        if deporte_id is not None:
            deporte = DeporteRepository.get_by_id(deporte_id)
            if not deporte:
                raise ValidationError(f"No se encontró el deporte con ID {deporte_id}")

        if fecha and fecha < timezone.now():
            raise ValidationError("No se puede cambiar la fecha del evento al pasado")

        deporte_objetivo = deporte_id if deporte_id is not None else getattr(evento, 'deporte_id', None)
        EventoService._validar_relaciones_opcionales(
            deporte_id=deporte_objetivo,
            sede_id=sede_id,
            categoria_id=categoria_id,
            arbitro_id=arbitro_id,
        )

        kwargs = {
            'nombre': nombre,
            'deporte_id': deporte_id,
            'fecha': fecha,
            'lugar': lugar,
            'descripcion': descripcion,
        }
        if sede_id is not None:
            kwargs['sede_id'] = sede_id
        if categoria_id is not None:
            kwargs['categoria_id'] = categoria_id
        if arbitro_id is not None:
            kwargs['arbitro_id'] = arbitro_id

        return EventoRepository.update(evento, **kwargs)

    @staticmethod
    def eliminar(evento_id: int) -> bool:
        """Eliminar un evento con validaciones de negocio"""
        evento = EventoRepository.get_by_id(evento_id)
        if not evento:
            raise ValidationError(f"No se encontró el evento con ID {evento_id}")

        return EventoRepository.delete(evento_id)

    @staticmethod
    def obtener_inscripciones(evento_id: int):
        """Obtener las inscripciones de un evento"""
        evento = EventoRepository.get_by_id(evento_id)
        if not evento:
            raise ValidationError(f"No se encontró el evento con ID {evento_id}")

        if hasattr(EventoRepository, 'get_inscripciones'):
            return EventoRepository.get_inscripciones(evento_id)
        return evento.eventoparticipante_set.select_related('participante').all()

    @staticmethod
    def contar_inscripciones(evento_id: int) -> int:
        """Contar cuántos participantes están inscritos en un evento"""
        evento = EventoRepository.get_by_id(evento_id)
        if not evento:
            raise ValidationError(f"No se encontró el evento con ID {evento_id}")

        if hasattr(EventoRepository, 'contar_inscripciones'):
            return EventoRepository.contar_inscripciones(evento_id)
        return evento.participantes.count()

    @staticmethod
    def inscribir_participante(evento_id: int, participante_id: int, numero_inscripcion: str = None) -> bool:
        """Inscribir un participante a un evento con validaciones de negocio"""
        evento = EventoRepository.get_by_id(evento_id)
        if not evento:
            raise ValidationError(f"No se encontró el evento con ID {evento_id}")

        participante = ParticipanteRepository.get_by_id(participante_id)
        if not participante:
            raise ValidationError(f"No se encontró el participante con ID {participante_id}")

        if evento.participantes.filter(pk=participante_id).exists():
            raise ValidationError(
                f"El participante '{participante.nombre_completo}' ya está inscrito en este evento"
            )

        if evento.fecha < timezone.now():
            raise ValidationError("No se pueden inscribir participantes a eventos pasados")

        # Validar capacidad máxima de la sede si el evento tiene sede asignada
        sede = getattr(evento, 'sede', None)
        if sede is not None:
            if not getattr(sede, 'disponible', True):
                raise ValidationError(f"La sede '{sede.nombre}' del evento no está disponible")
            inscritos_actuales = (
                EventoRepository.contar_inscripciones(evento_id)
                if hasattr(EventoRepository, 'contar_inscripciones')
                else evento.participantes.count()
            )
            if inscritos_actuales >= sede.capacidad:
                raise ValidationError(
                    f"El evento alcanzó la capacidad máxima de la sede '{sede.nombre}' ({sede.capacidad} cupos)"
                )

        # Autogenerar número de inscripción si no se proporciona
        if not numero_inscripcion or not str(numero_inscripcion).strip():
            numero_inscripcion = f"INS-{evento_id}-{participante_id}"
        else:
            numero_inscripcion = str(numero_inscripcion).strip()

        EventoRepository.agregar_participante(evento_id, participante_id, numero_inscripcion)
        return True

    @staticmethod
    def desinscribir_participante(evento_id: int, participante_id: int) -> bool:
        """Desinscribir un participante de un evento"""
        evento = EventoRepository.get_by_id(evento_id)
        if not evento:
            raise ValidationError(f"No se encontró el evento con ID {evento_id}")

        participante = ParticipanteRepository.get_by_id(participante_id)
        if not participante:
            raise ValidationError(f"No se encontró el participante con ID {participante_id}")

        if not evento.participantes.filter(pk=participante_id).exists():
            raise ValidationError(
                f"El participante '{participante.nombre_completo}' no está inscrito en este evento"
            )

        return EventoRepository.remover_participante(evento_id, participante_id)
