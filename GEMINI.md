# Guía de Arquitectura y Contrato de Equipo — Sistema de Eventos Deportivos (4 Capas / 4 Nodos)

Este repositorio implementa un **Sistema de Eventos Deportivos** en Django + PostgreSQL + Nginx organizado en **4 Capas = 4 Nodos Docker**, diseñado para que **4 personas trabajen en paralelo sin pisarse archivos**.

---

## 1. Regla de Oro: Propiedad de Archivos por Nodo

Cada integrante (y su agente IA) **SOLO debe modificar los archivos de su nodo** en su propia rama Git:

| Nodo / Miembro | Rama Git | Carpeta / Archivos exclusivos (SOLO TOCAR ESTO) | NO TOCAR |
| :--- | :--- | :--- | :--- |
| **Nodo 1 — Presentación (UI)** | `feat/nodo1-presentacion` | `eventos/capa_presentacion/templates/eventos/*.html`, `static/css/`, `nginx/default.conf` | `capa_controladores/`, `capa_negocio/`, `capa_datos/` |
| **Nodo 2 — Controladores** | `feat/nodo2-controladores` | `eventos/capa_controladores/views.py`, `forms.py`, `urls.py` | `capa_presentacion/`, `capa_negocio/`, `capa_datos/` |
| **Nodo 3 — Lógica de Negocio** | `feat/nodo3-negocio` | `eventos/capa_negocio/services.py`, `node_server.py`, `eventos/tests.py` | `capa_presentacion/`, `capa_controladores/`, `capa_datos/` |
| **Nodo 4 — Acceso a Datos** | `feat/nodo4-datos` | `eventos/capa_datos/models.py`, `repositories.py`, `eventos/models.py`, `eventos/admin.py`, `eventos/migrations/` | `capa_presentacion/`, `capa_controladores/`, `capa_negocio/` |

### Reglas Arquitectónicas Estrictas
1. **Capa de Presentación (`capa_presentacion`)**: Solo HTML/Bootstrap/CSS y templates Django. Cero lógica de negocio.
2. **Capa de Controladores (`capa_controladores`)**: Recibe HTTP, valida formato con `forms.py`, llama **únicamente** a `eventos.capa_negocio.services` (nunca a `repositories` ni `.save()` directo) y renderiza templates.
3. **Capa de Negocio (`capa_negocio`)**: Valida todas las reglas de negocio, lanza `django.core.exceptions.ValidationError` ante errores y llama **únicamente** a `eventos.capa_datos.repositories`.
4. **Capa de Datos (`capa_datos`)**: Define modelos ORM (todos con `app_label = 'eventos'` en `class Meta`) y repositorios con `@staticmethod`. Todo modelo nuevo debe re-exportarse en `eventos/models.py` y registrarse en `eventos/admin.py`.

---

## 2. Contrato Compartido para los 5 Módulos Nuevos

Todos los nodos deben respetar **exactamente** estos nombres de modelos, campos, métodos y URLs para que el código encaje al hacer merge.

### Módulo 1: Equipos / Clubes (`Equipo`)
- **Modelo (`capa_datos/models.py`)**:
  - `nombre`: `CharField(max_length=100, unique=True)`
  - `deporte`: `ForeignKey(Deporte, on_delete=models.CASCADE, related_name='equipos')`
  - `ciudad`: `CharField(max_length=100)`
  - `fecha_fundacion`: `DateField(blank=True, null=True)`
  - `fecha_creacion`: `DateTimeField(auto_now_add=True)`
- **Repositorio (`EquipoRepository`)**: `get_all()`, `get_by_id(equipo_id)`, `get_by_nombre(nombre)`, `get_by_deporte(deporte_id)`, `create(nombre, deporte_id, ciudad, fecha_fundacion=None)`, `update(equipo, nombre=None, deporte_id=None, ciudad=None, fecha_fundacion=None)`, `delete(equipo_id)`.
- **Servicio (`EquipoService`)**: `obtener_todos()`, `obtener_por_id(equipo_id)`, `obtener_por_deporte(deporte_id)`, `crear(...)`, `actualizar(...)`, `eliminar(equipo_id)`.
  - *Reglas*: nombre y ciudad obligatorios; nombre único; deporte debe existir.
- **URLs (`eventos:...`)**: `lista_equipos` (`/equipos/`), `crear_equipo` (`/equipos/crear/`), `detalle_equipo` (`/equipos/<int:pk>/`), `editar_equipo` (`/equipos/<int:pk>/editar/`), `eliminar_equipo` (`/equipos/<int:pk>/eliminar/`).
- **Templates**: `lista_equipos.html`, `crear_equipo.html`, `detalle_equipo.html`, `eliminar_equipo.html`.

### Módulo 2: Sedes / Escenarios Deportivos (`Sede`)
- **Modelo (`capa_datos/models.py`)**:
  - `nombre`: `CharField(max_length=150, unique=True)`
  - `direccion`: `CharField(max_length=250)`
  - `ciudad`: `CharField(max_length=100)`
  - `capacidad`: `PositiveIntegerField(default=100)`
  - `disponible`: `BooleanField(default=True)`
  - `fecha_creacion`: `DateTimeField(auto_now_add=True)`
  - *Relación en `Evento`*: `sede = ForeignKey(Sede, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos')`
- **Repositorio (`SedeRepository`)**: `get_all()`, `get_by_id(sede_id)`, `get_by_nombre(nombre)`, `get_disponibles()`, `create(nombre, direccion, ciudad, capacidad=100, disponible=True)`, `update(sede, ...)`, `delete(sede_id)`.
- **Servicio (`SedeService`)**: `obtener_todos()`, `obtener_por_id(sede_id)`, `obtener_disponibles()`, `crear(...)`, `actualizar(...)`, `eliminar(sede_id)`.
  - *Reglas*: nombre, dirección y ciudad obligatorios; nombre único; capacidad > 0; no eliminar sede si tiene eventos asociados.
- **URLs (`eventos:...`)**: `lista_sedes`, `crear_sede`, `detalle_sede`, `editar_sede`, `eliminar_sede`.
- **Templates**: `lista_sedes.html`, `crear_sede.html`, `detalle_sede.html`, `eliminar_sede.html`.

### Módulo 3: Categorías por Evento (`Categoria`)
- **Modelo (`capa_datos/models.py`)**:
  - `nombre`: `CharField(max_length=100, unique=True)` (ej. Sub-18, Libre, Senior)
  - `descripcion`: `TextField(blank=True, null=True)`
  - `edad_minima`: `PositiveIntegerField(blank=True, null=True)`
  - `edad_maxima`: `PositiveIntegerField(blank=True, null=True)`
  - `fecha_creacion`: `DateTimeField(auto_now_add=True)`
  - *Relación en `Evento`*: `categoria = ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos')`
- **Repositorio (`CategoriaRepository`)**: `get_all()`, `get_by_id(categoria_id)`, `get_by_nombre(nombre)`, `create(nombre, descripcion=None, edad_minima=None, edad_maxima=None)`, `update(categoria, ...)`, `delete(categoria_id)`.
- **Servicio (`CategoriaService`)**: `obtener_todos()`, `obtener_por_id(categoria_id)`, `crear(...)`, `actualizar(...)`, `eliminar(categoria_id)`.
  - *Reglas*: nombre obligatorio y único; si existen `edad_minima` y `edad_maxima`, `edad_minima <= edad_maxima`; no eliminar si tiene eventos asociados.
- **URLs (`eventos:...`)**: `lista_categorias`, `crear_categoria`, `detalle_categoria`, `editar_categoria`, `eliminar_categoria`.
- **Templates**: `lista_categorias.html`, `crear_categoria.html`, `detalle_categoria.html`, `eliminar_categoria.html`.

### Módulo 4: Árbitros / Jueces (`Arbitro`)
- **Modelo (`capa_datos/models.py`)**:
  - `nombre`: `CharField(max_length=100)`
  - `apellido`: `CharField(max_length=100)`
  - `email`: `EmailField(unique=True)`
  - `licencia`: `CharField(max_length=50, unique=True)`
  - `deporte`: `ForeignKey(Deporte, on_delete=models.CASCADE, related_name='arbitros')`
  - `fecha_creacion`: `DateTimeField(auto_now_add=True)`
  - *Relación en `Evento`*: `arbitro = ForeignKey(Arbitro, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos')`
- **Repositorio (`ArbitroRepository`)**: `get_all()`, `get_by_id(arbitro_id)`, `get_by_email(email)`, `get_by_licencia(licencia)`, `get_by_deporte(deporte_id)`, `create(nombre, apellido, email, licencia, deporte_id)`, `update(arbitro, ...)`, `delete(arbitro_id)`.
- **Servicio (`ArbitroService`)**: `obtener_todos()`, `obtener_por_id(arbitro_id)`, `obtener_por_deporte(deporte_id)`, `crear(...)`, `actualizar(...)`, `eliminar(arbitro_id)`.
  - *Reglas*: nombre, apellido, email y licencia obligatorios; email y licencia únicos; email normalizado a minúsculas; deporte debe existir; no eliminar si tiene eventos asignados.
- **URLs (`eventos:...`)**: `lista_arbitros`, `crear_arbitro`, `detalle_arbitro`, `editar_arbitro`, `eliminar_arbitro`.
- **Templates**: `lista_arbitros.html`, `crear_arbitro.html`, `detalle_arbitro.html`, `eliminar_arbitro.html`.

### Módulo 5: Funcionalidades sobre la Inscripción (`EventoParticipante`)
- **Datos**: Mantener `EventoParticipante` (opcionalmente agregar campo `estado = CharField(max_length=20, default='confirmada')`). Agregar en `EventoRepository`: `get_inscripciones(evento_id)` y `contar_inscripciones(evento_id)`.
- **Negocio (`EventoService`)**: Ya existen `inscribir_participante(evento_id, participante_id, numero_inscripcion=None)` y `desinscribir_participante(evento_id, participante_id)`. Agregar validación de capacidad máxima si el evento tiene `sede` asignada (`contar_inscripciones < evento.sede.capacidad`) y autogenerar `numero_inscripcion` si viene vacío.
- **Controladores (`capa_controladores/views.py` + `urls.py`)**:
  - `inscribir_participante(request, pk)` (POST) → URL `eventos/<int:pk>/inscribir/` (`name='inscribir_participante'`)
  - `desinscribir_participante(request, pk, participante_id)` (POST) → URL `eventos/<int:pk>/desinscribir/<int:participante_id>/` (`name='desinscribir_participante'`)
- **Presentación (`detalle_evento.html`)**:
  - Mostrar formulario selector de participante para inscribir (POST a `eventos:inscribir_participante`).
  - Mostrar tabla de participantes inscritos con botón "Desinscribir" (POST a `eventos:desinscribir_participante`).
  - Mostrar Sede, Categoría y Árbitro asignados al evento.

---

## 3. Flujo Git y Orden de Integración

1. Todos parten de `main` actualizado (`git pull origin main`).
2. Cada integrante crea su rama (`git checkout -b feat/nodoX-...`).
3. **Orden de merge a `main`** (de abajo hacia arriba):
   1. `feat/nodo4-datos` (desbloquea migraciones y modelos)
   2. `feat/nodo3-negocio` (hace `pull` de `main`, prueba servicios y hace merge)
   3. `feat/nodo2-controladores` (hace `pull` de `main`, conecta forms/views/urls y hace merge)
   4. `feat/nodo1-presentacion` (hace `pull` de `main`, integra templates y valida en Docker)

---

## 4. Comandos de Verificación y Docker

### En local (Windows PowerShell)
```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test -v 2
```

### En Docker (4 Nodos)
```bash
docker compose up --build
```
- **Nodo 1 (Presentación / Nginx):** `http://localhost:8080/`
- **Nodo 2 (Controladores / Django):** `http://localhost:8000/`
- **Nodo 3 (Negocio / Status):** `http://localhost:8080/negocio/status` o `http://localhost:8001/status`
- **Nodo 4 (Datos / PostgreSQL):** `localhost:5432` (`eventos_db`)

### Si se ejecuta en 4 PCs físicas (LAN)
- En `docker-compose.yml`, cambiar `POSTGRES_HOST=nodo_datos` por la IP del **Nodo 4**.
- En `nginx/default.conf`, cambiar `nodo_controladores` y `nodo_negocio` por las IPs del **Nodo 2** y **Nodo 3**.
