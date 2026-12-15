from datetime import timedelta
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from eventos.capa_datos.repositories import DeporteRepository
from eventos.capa_negocio.services import DeporteService, EventoService, ParticipanteService


class Arquitectura4CapasTest(TestCase):
    """Pruebas de verificación de la arquitectura en 4 capas"""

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

    def test_capa_negocio_inscripcion_participante(self):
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

        self.assertTrue(EventoService.inscribir_participante(evento.id, participante.id))
        with self.assertRaises(ValidationError):
            EventoService.inscribir_participante(evento.id, participante.id)

    def test_capa_controladores_y_presentacion_home(self):
        response = self.client.get(reverse('eventos:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'eventos/home.html')
