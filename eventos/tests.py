from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from eventos.capa_datos.repositories import DeporteRepository
from eventos.capa_negocio import services
from eventos.capa_negocio.node_server import obtener_estado_negocio
from eventos.capa_negocio.services import (
    ArbitroService,
    CategoriaService,
    DeporteService,
    EquipoService,
    EventoService,
    ParticipanteService,
    SedeService,
)


class Arquitectura4CapasTest(TestCase):
    """Pruebas de integración sobre las entidades base de las 4 capas"""

    def test_capa_datos_y_negocio_deporte(self):
        deporte = DeporteService.crear(nombre="Fútbol", descripcion="Deporte de equipo")
        self.assertIsNotNone(deporte.id)
        self.assertEqual(DeporteRepository.get_by_id(deporte.id).nombre, "Fútbol")

        with self.assertRaises(ValidationError):
            DeporteService.crear(nombre="Fútbol")

    def test_capa_negocio_evento_no_en_pasado(self):
        deporte = DeporteService.crear(nombre="Atletismo")
        fecha_pasada = timezone.now() - timedelta(days=1)

        with self.assertRaises(ValidationError):
            EventoService.crear(
                nombre="Maratón Pasada",
                deporte_id=deporte.id,
                fecha=fecha_pasada,
                lugar="Estadio Central"
            )

    def test_capa_negocio_inscripcion_y_desinscripcion(self):
        deporte = DeporteService.crear(nombre="Natación")
        evento = EventoService.crear(
            nombre="Copa Verano",
            deporte_id=deporte.id,
            fecha=timezone.now() + timedelta(days=5),
            lugar="Piscina Olímpica"
        )
        participante = ParticipanteService.crear(
            nombre="Ana",
            apellido="Pérez",
            email="ANA@EXAMPLE.COM"
        )
        self.assertEqual(participante.email, "ana@example.com")

        # Inscripción con autogeneración de número de inscripción
        self.assertTrue(EventoService.inscribir_participante(evento.id, participante.id))
        inscripciones = EventoService.obtener_inscripciones(evento.id)
        self.assertEqual(inscripciones.count(), 1)
        self.assertEqual(inscripciones.first().numero_inscripcion, f"INS-{evento.id}-{participante.id}")
        self.assertEqual(EventoService.contar_inscripciones(evento.id), 1)

        # Rechazar duplicado
        with self.assertRaises(ValidationError):
            EventoService.inscribir_participante(evento.id, participante.id)

        # Desinscribir y verificar que ya no esté inscrito
        self.assertTrue(EventoService.desinscribir_participante(evento.id, participante.id))
        self.assertEqual(EventoService.contar_inscripciones(evento.id), 0)

        with self.assertRaises(ValidationError):
            EventoService.desinscribir_participante(evento.id, participante.id)

    def test_capa_controladores_y_presentacion_home(self):
        response = self.client.get(reverse('eventos:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'eventos/home.html')

    def test_node_server_estado_negocio(self):
        estado = obtener_estado_negocio()
        self.assertEqual(estado['nodo'], 'nodo_negocio')
        self.assertEqual(estado['estado'], 'activo')
        self.assertIn('EquipoService', estado['servicios_registrados'])
        self.assertIn('SedeService', estado['servicios_registrados'])
        self.assertIn('CategoriaService', estado['servicios_registrados'])
        self.assertIn('ArbitroService', estado['servicios_registrados'])


class EquipoServiceTest(TestCase):
    """Pruebas unitarias de Nodo 3 para el módulo Equipo / Club"""

    def setUp(self):
        self.deporte = DeporteService.crear(nombre="Baloncesto")
        self.mock_repo = MagicMock()

    def test_crear_equipo_valido(self):
        self.mock_repo.get_by_nombre.return_value = None
        self.mock_repo.create.return_value = SimpleNamespace(id=1, nombre="Leones")

        with patch.object(services, 'EquipoRepository', self.mock_repo):
            equipo = EquipoService.crear(
                nombre="  Leones  ",
                deporte_id=self.deporte.id,
                ciudad="  Quito  ",
                fecha_fundacion=timezone.now().date() - timedelta(days=365)
            )

        self.assertEqual(equipo.nombre, "Leones")
        self.mock_repo.create.assert_called_once()

    def test_crear_equipo_validaciones_error(self):
        self.mock_repo.get_by_nombre.return_value = None
        with patch.object(services, 'EquipoRepository', self.mock_repo):
            # Nombre vacío
            with self.assertRaises(ValidationError):
                EquipoService.crear(nombre="   ", deporte_id=self.deporte.id, ciudad="Quito")
            # Ciudad vacía
            with self.assertRaises(ValidationError):
                EquipoService.crear(nombre="Leones", deporte_id=self.deporte.id, ciudad="")
            # Deporte inexistente
            with self.assertRaises(ValidationError):
                EquipoService.crear(nombre="Leones", deporte_id=9999, ciudad="Quito")
            # Fecha de fundación en el futuro
            with self.assertRaises(ValidationError):
                EquipoService.crear(
                    nombre="Leones",
                    deporte_id=self.deporte.id,
                    ciudad="Quito",
                    fecha_fundacion=timezone.now().date() + timedelta(days=10)
                )
            # Nombre duplicado
            self.mock_repo.get_by_nombre.return_value = SimpleNamespace(id=1, nombre="Leones")
            with self.assertRaises(ValidationError):
                EquipoService.crear(nombre="Leones", deporte_id=self.deporte.id, ciudad="Quito")

    def test_actualizar_y_eliminar_equipo(self):
        equipo_mock = SimpleNamespace(id=1, nombre="Leones", deporte_id=self.deporte.id, ciudad="Quito")
        self.mock_repo.get_by_id.return_value = equipo_mock
        self.mock_repo.get_by_nombre.return_value = None
        self.mock_repo.update.return_value = equipo_mock
        self.mock_repo.delete.return_value = True

        with patch.object(services, 'EquipoRepository', self.mock_repo):
            EquipoService.actualizar(1, nombre="Tigres", ciudad="Guayaquil")
            self.mock_repo.update.assert_called_once()

            self.assertTrue(EquipoService.eliminar(1))
            self.mock_repo.delete.assert_called_once_with(1)

            self.mock_repo.get_by_id.return_value = None
            with self.assertRaises(ValidationError):
                EquipoService.eliminar(999)


class SedeServiceTest(TestCase):
    """Pruebas unitarias de Nodo 3 para el módulo Sede / Escenario Deportivo"""

    def setUp(self):
        self.mock_repo = MagicMock()

    def test_crear_sede_valida_y_errores(self):
        self.mock_repo.get_by_nombre.return_value = None
        self.mock_repo.create.return_value = SimpleNamespace(id=1, nombre="Estadio Olímpico", capacidad=5000)

        with patch.object(services, 'SedeRepository', self.mock_repo):
            sede = SedeService.crear("Estadio Olímpico", "Av. Principal 123", "Quito", capacidad=5000)
            self.assertEqual(sede.capacidad, 5000)

            with self.assertRaises(ValidationError):
                SedeService.crear("Estadio", "Dir", "Quito", capacidad=0)

            with self.assertRaises(ValidationError):
                SedeService.crear("", "Dir", "Quito", capacidad=100)

            self.mock_repo.get_by_nombre.return_value = SimpleNamespace(id=1, nombre="Estadio Olímpico")
            with self.assertRaises(ValidationError):
                SedeService.crear("Estadio Olímpico", "Dir", "Quito", capacidad=100)

    def test_no_eliminar_sede_con_eventos(self):
        eventos_mgr = MagicMock()
        eventos_mgr.exists.return_value = True
        sede_con_eventos = SimpleNamespace(id=1, nombre="Coliseo", eventos=eventos_mgr)
        self.mock_repo.get_by_id.return_value = sede_con_eventos

        with patch.object(services, 'SedeRepository', self.mock_repo):
            with self.assertRaises(ValidationError):
                SedeService.eliminar(1)

            eventos_mgr.exists.return_value = False
            self.mock_repo.delete.return_value = True
            self.assertTrue(SedeService.eliminar(1))


class CategoriaServiceTest(TestCase):
    """Pruebas unitarias de Nodo 3 para el módulo Categoría por Evento"""

    def setUp(self):
        self.mock_repo = MagicMock()

    def test_crear_categoria_y_rango_edades(self):
        self.mock_repo.get_by_nombre.return_value = None
        self.mock_repo.create.return_value = SimpleNamespace(id=1, nombre="Sub-18", edad_minima=14, edad_maxima=18)

        with patch.object(services, 'CategoriaRepository', self.mock_repo):
            cat = CategoriaService.crear(nombre="Sub-18", edad_minima=14, edad_maxima=18)
            self.assertEqual(cat.nombre, "Sub-18")

            # edad_minima > edad_maxima
            with self.assertRaises(ValidationError):
                CategoriaService.crear(nombre="Invalida", edad_minima=25, edad_maxima=18)

            # Edad negativa
            with self.assertRaises(ValidationError):
                CategoriaService.crear(nombre="Negativa", edad_minima=-1, edad_maxima=18)

    def test_no_eliminar_categoria_con_eventos(self):
        eventos_mgr = MagicMock()
        eventos_mgr.exists.return_value = True
        self.mock_repo.get_by_id.return_value = SimpleNamespace(id=1, nombre="Libre", eventos=eventos_mgr)

        with patch.object(services, 'CategoriaRepository', self.mock_repo):
            with self.assertRaises(ValidationError):
                CategoriaService.eliminar(1)


class ArbitroServiceTest(TestCase):
    """Pruebas unitarias de Nodo 3 para el módulo Árbitro / Juez"""

    def setUp(self):
        self.deporte = DeporteService.crear(nombre="Tenis")
        self.mock_repo = MagicMock()

    def test_crear_arbitro_valido_y_normalizacion(self):
        self.mock_repo.get_by_email.return_value = None
        self.mock_repo.get_by_licencia.return_value = None
        self.mock_repo.create.return_value = SimpleNamespace(
            id=1, nombre="Carlos", apellido="Ruiz", email="carlos@arb.com", licencia="LIC-001"
        )

        with patch.object(services, 'ArbitroRepository', self.mock_repo):
            arb = ArbitroService.crear(
                nombre=" Carlos ",
                apellido=" Ruiz ",
                email=" CARLOS@ARB.COM ",
                licencia=" lic-001 ",
                deporte_id=self.deporte.id
            )
            self.assertEqual(arb.email, "carlos@arb.com")
            self.mock_repo.create.assert_called_once_with(
                nombre="Carlos",
                apellido="Ruiz",
                email="carlos@arb.com",
                licencia="LIC-001",
                deporte_id=self.deporte.id
            )

    def test_crear_arbitro_validaciones_error(self):
        self.mock_repo.get_by_email.return_value = None
        self.mock_repo.get_by_licencia.return_value = None

        with patch.object(services, 'ArbitroRepository', self.mock_repo):
            # Email inválido
            with self.assertRaises(ValidationError):
                ArbitroService.crear("Carlos", "Ruiz", "correo-invalido", "LIC-001", self.deporte.id)

            # Licencia duplicada
            self.mock_repo.get_by_licencia.return_value = SimpleNamespace(id=2)
            with self.assertRaises(ValidationError):
                ArbitroService.crear("Carlos", "Ruiz", "carlos@arb.com", "LIC-001", self.deporte.id)

            # Deporte inexistente
            self.mock_repo.get_by_licencia.return_value = None
            with self.assertRaises(ValidationError):
                ArbitroService.crear("Carlos", "Ruiz", "carlos@arb.com", "LIC-002", 9999)

    def test_no_eliminar_arbitro_con_eventos(self):
        eventos_mgr = MagicMock()
        eventos_mgr.exists.return_value = True
        self.mock_repo.get_by_id.return_value = SimpleNamespace(
            id=1, nombre="Carlos", apellido="Ruiz", eventos=eventos_mgr
        )

        with patch.object(services, 'ArbitroRepository', self.mock_repo):
            with self.assertRaises(ValidationError):
                ArbitroService.eliminar(1)


class EventoReglasAvanzadasTest(TestCase):
    """Pruebas unitarias de Nodo 3 para capacidad de sede y relaciones de Evento"""

    def setUp(self):
        self.deporte = DeporteService.crear(nombre="Voleibol")
        self.otro_deporte = DeporteService.crear(nombre="Ciclismo")

    def test_inscripcion_respeta_capacidad_sede(self):
        participantes_mgr = MagicMock()
        participantes_mgr.filter.return_value.exists.return_value = False
        participantes_mgr.count.return_value = 2

        sede_llena = SimpleNamespace(id=1, nombre="Cancha Norte", capacidad=2, disponible=True)
        evento_mock = SimpleNamespace(
            id=10,
            fecha=timezone.now() + timedelta(days=3),
            participantes=participantes_mgr,
            sede=sede_llena,
        )
        participante_mock = SimpleNamespace(id=5, nombre_completo="Luis Gómez")

        with patch.object(services.EventoRepository, 'get_by_id', return_value=evento_mock), \
             patch.object(services.EventoRepository, 'contar_inscripciones', return_value=2, create=True), \
             patch.object(services.ParticipanteRepository, 'get_by_id', return_value=participante_mock):
            with self.assertRaises(ValidationError):
                EventoService.inscribir_participante(10, 5)

    def test_crear_evento_rechaza_sede_no_disponible_o_arbitro_otro_deporte(self):
        mock_sede_repo = MagicMock()
        mock_sede_repo.get_by_id.return_value = SimpleNamespace(id=1, nombre="Sede Cerrada", disponible=False)

        mock_arb_repo = MagicMock()
        mock_arb_repo.get_by_id.return_value = SimpleNamespace(id=2, deporte_id=self.otro_deporte.id)

        fecha_futura = timezone.now() + timedelta(days=10)

        with patch.object(services, 'SedeRepository', mock_sede_repo):
            with self.assertRaises(ValidationError):
                EventoService.crear("Torneo", self.deporte.id, fecha_futura, "Estadio", sede_id=1)

        with patch.object(services, 'ArbitroRepository', mock_arb_repo):
            with self.assertRaises(ValidationError):
                EventoService.crear("Torneo", self.deporte.id, fecha_futura, "Estadio", arbitro_id=2)
