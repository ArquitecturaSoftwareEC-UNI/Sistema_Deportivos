"""
Servidor de estado del Nodo 3 (Capa de Lógica de Negocio).
Permite ejecutar y monitorear la capa de negocio de forma independiente en Docker.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'eventos_deportivos.settings')

import django  # noqa: E402

django.setup()

from eventos.capa_negocio.services import (  # noqa: E402
    ArbitroService,
    CategoriaService,
    DeporteService,
    EquipoService,
    EventoService,
    ParticipanteService,
    SedeService,
)


def _contar_seguro(service_cls):
    """Obtiene el conteo de un servicio; si Nodo 4 aún no integró su tabla/repo, lo indica."""
    try:
        return service_cls.obtener_todos().count()
    except RuntimeError:
        return 'pendiente_nodo_datos'


def obtener_estado_negocio():
    """Construye el reporte JSON del estado del Nodo 3."""
    return {
        'nodo': 'nodo_negocio',
        'capa': 'Capa de Lógica de Negocio (Services)',
        'estado': 'activo',
        'servicios_registrados': [
            'DeporteService',
            'ParticipanteService',
            'EventoService',
            'EquipoService',
            'SedeService',
            'CategoriaService',
            'ArbitroService',
        ],
        'resumen': {
            'total_deportes': DeporteService.obtener_todos().count(),
            'total_eventos': EventoService.obtener_todos().count(),
            'total_participantes': ParticipanteService.obtener_todos().count(),
            'total_equipos': _contar_seguro(EquipoService),
            'total_sedes': _contar_seguro(SedeService),
            'total_categorias': _contar_seguro(CategoriaService),
            'total_arbitros': _contar_seguro(ArbitroService),
        },
    }


class NegocioHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ('/', '/health', '/status'):
            try:
                payload = obtener_estado_negocio()
                status = 200
            except Exception as exc:
                payload = {
                    'nodo': 'nodo_negocio',
                    'capa': 'Capa de Lógica de Negocio (Services)',
                    'estado': 'esperando_bd',
                    'detalle': str(exc),
                }
                status = 503

            body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()


if __name__ == '__main__':
    port = int(os.environ.get('NEGOCIO_PORT', '8001'))
    server = HTTPServer(('0.0.0.0', port), NegocioHandler)
    print(f"[nodo_negocio] Capa de Lógica de Negocio escuchando en puerto {port}...")
    server.serve_forever()
