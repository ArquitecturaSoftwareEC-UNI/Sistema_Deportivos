# Arquitectura en 4 Capas y 4 Nodos - Sistema de Eventos Deportivos

## Visión General

El proyecto fue reestructurado de **3 capas** a una **Arquitectura en 4 Capas** mapeada a **4 Nodos en Docker**, permitiendo que cada miembro del equipo sea responsable de una capa independiente:

```text
┌────────────────────────────────────────────────────────────────────┐
│  NODO 1 — CAPA DE PRESENTACIÓN (UI / Nginx)                        │
│  - eventos/capa_presentacion/templates/eventos/*.html              │
│  - static/css/style.css                                            │
│  - nginx/default.conf (puerto 8080)                                │
└────────────────────────────────┬───────────────────────────────────┘
                                 │ HTTP
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  NODO 2 — CAPA DE CONTROLADORES / APLICACIÓN (Django Views)        │
│  - eventos/capa_controladores/views.py                             │
│  - eventos/capa_controladores/forms.py                             │
│  - eventos/capa_controladores/urls.py  (puerto 8000)               │
└────────────────────────────────┬───────────────────────────────────┘
                                 │ Invoca Services
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  NODO 3 — CAPA DE LÓGICA DE NEGOCIO (Services)                     │
│  - eventos/capa_negocio/services.py                                │
│  - eventos/capa_negocio/node_server.py (puerto 8001)               │
└────────────────────────────────┬───────────────────────────────────┘
                                 │ Invoca Repositories
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  NODO 4 — CAPA DE ACCESO A DATOS / PERSISTENCIA (ORM + PostgreSQL) │
│  - eventos/capa_datos/models.py                                    │
│  - eventos/capa_datos/repositories.py                              │
│  - PostgreSQL 15 (puerto 5432)                                     │
└────────────────────────────────────────────────────────────────────┘
```

## Estructura de Carpetas

```text
NCapas/
├── docker-compose.yml               # Orquestación de los 4 nodos
├── Dockerfile                       # Imagen base Python/Django
├── nginx/
│   └── default.conf                 # Configuración del Nodo 1 (Presentación)
├── eventos_deportivos/
│   └── settings.py                  # Configurado para 4 capas y PostgreSQL/SQLite
└── eventos/
    ├── capa_presentacion/           # Nodo 1: Templates HTML
    │   └── templates/eventos/
    ├── capa_controladores/          # Nodo 2: Views, Forms, URLs
    │   ├── views.py
    │   ├── forms.py
    │   └── urls.py
    ├── capa_negocio/                # Nodo 3: Services y servidor de estado
    │   ├── services.py
    │   └── node_server.py
    ├── capa_datos/                  # Nodo 4: Models y Repositories
    │   ├── models.py
    │   └── repositories.py
    ├── models.py                    # Puente Django → capa_datos.models
    ├── urls.py                      # Puente Django → capa_controladores.urls
    ├── admin.py                     # Registro en Django Admin
    ├── tests.py                     # Pruebas unitarias de las 4 capas
    └── migrations/
```

## Despliegue en Docker (4 Nodos)

```bash
docker compose up --build
```

- **Aplicación web (vía Nodo 1 Presentación / Nginx):** `http://localhost:8080/`
- **Controladores directos (Nodo 2):** `http://localhost:8000/`
- **Estado de la Capa de Negocio (Nodo 3):** `http://localhost:8080/negocio/status` o `http://localhost:8001/status`
- **Base de Datos PostgreSQL (Nodo 4):** `localhost:5432` (`eventos_db`)
