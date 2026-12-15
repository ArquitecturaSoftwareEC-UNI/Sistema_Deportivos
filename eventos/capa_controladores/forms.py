"""
Formularios de la Capa de Controladores (Nodo 2).

Reglas de esta capa:
- Los formularios SOLO validan formato (campos obligatorios, tipos, rangos simples).
  Las reglas de negocio (nombres únicos, no borrar con eventos, cupo, etc.)
  las valida la Capa de Negocio (Nodo 3) y llegan como ValidationError.
- No se usan ModelForm: los controladores no dependen de los modelos de la
  Capa de Datos. Las opciones de los <select> se piden a los services.
- Los campos de selección devuelven IDs enteros (p. ej. cleaned_data['deporte'] == 3).
"""
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

FORMATO_FECHA_HORA = '%Y-%m-%dT%H:%M'


def opciones(servicio, metodo='obtener_todos', vacia=None):
    """Construye las opciones de un <select> a partir de un service: [(id, texto), ...]."""
    items = []
    if vacia is not None:
        items.append(('', vacia))
    if servicio is not None:
        items.extend((obj.pk, str(obj)) for obj in getattr(servicio, metodo)())
    return items


class FormularioBase(forms.Form):
    """Aplica las clases de Bootstrap a todos los widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            widget = campo.widget
            if isinstance(widget, forms.CheckboxInput):
                clase = 'form-check-input'
            elif isinstance(widget, forms.Select):
                clase = 'form-select'
            else:
                clase = 'form-control'
            widget.attrs.setdefault('class', clase)


def _id_obligatorio(etiqueta):
    return forms.TypedChoiceField(label=etiqueta, coerce=int, choices=())


def _id_opcional(etiqueta):
    return forms.TypedChoiceField(label=etiqueta, coerce=int, choices=(), required=False, empty_value=None)


# ==================== DEPORTE ====================

class DeporteForm(FormularioBase):
    nombre = forms.CharField(
        label='Nombre del Deporte', max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Ingrese el nombre del deporte'}),
    )
    descripcion = forms.CharField(
        label='Descripción', required=False,
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Descripción del deporte (opcional)'}),
    )


# ==================== PARTICIPANTE ====================

class ParticipanteForm(FormularioBase):
    nombre = forms.CharField(label='Nombre', max_length=100,
                             widget=forms.TextInput(attrs={'placeholder': 'Ingrese el nombre'}))
    apellido = forms.CharField(label='Apellido', max_length=100,
                               widget=forms.TextInput(attrs={'placeholder': 'Ingrese el apellido'}))
    email = forms.EmailField(label='Email',
                             widget=forms.EmailInput(attrs={'placeholder': 'ejemplo@correo.com'}))
    telefono = forms.CharField(label='Teléfono', max_length=20, required=False,
                               widget=forms.TextInput(attrs={'placeholder': 'Teléfono (opcional)'}))

    def clean_email(self):
        return self.cleaned_data['email'].lower()


# ==================== EVENTO ====================

class EventoForm(FormularioBase):
    nombre = forms.CharField(label='Nombre del Evento', max_length=200,
                             widget=forms.TextInput(attrs={'placeholder': 'Ingrese el nombre del evento'}))
    deporte = _id_obligatorio('Deporte')
    fecha = forms.DateTimeField(
        label='Fecha y Hora',
        input_formats=[FORMATO_FECHA_HORA, '%Y-%m-%d %H:%M', '%Y-%m-%d %H:%M:%S'],
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format=FORMATO_FECHA_HORA),
    )
    lugar = forms.CharField(label='Lugar', max_length=200,
                            widget=forms.TextInput(attrs={'placeholder': 'Ingrese el lugar del evento'}))
    descripcion = forms.CharField(label='Descripción', required=False,
                                  widget=forms.Textarea(attrs={'rows': 4}))
    # Módulos nuevos (opcionales en el modelo: SET_NULL, null=True)
    sede = _id_opcional('Sede')
    categoria = _id_opcional('Categoría')
    arbitro = _id_opcional('Árbitro')

    def __init__(self, *args, deportes=(), sedes=(), categorias=(), arbitros=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['deporte'].choices = [('', 'Seleccione un deporte')] + list(deportes)
        opcionales = (
            ('sede', sedes, 'Sin sede asignada'),
            ('categoria', categorias, 'Sin categoría'),
            ('arbitro', arbitros, 'Sin árbitro asignado'),
        )
        for nombre, items, texto_vacio in opcionales:
            if items is None:
                # El módulo aún no está disponible en la capa de negocio: no se muestra el campo
                del self.fields[nombre]
            else:
                self.fields[nombre].choices = [('', texto_vacio)] + list(items)

    def clean_fecha(self):
        fecha = self.cleaned_data['fecha']
        if fecha < timezone.now():
            raise ValidationError('No se pueden crear eventos en el pasado')
        return fecha


# ==================== EQUIPO ====================

class EquipoForm(FormularioBase):
    nombre = forms.CharField(label='Nombre del Equipo', max_length=100,
                             widget=forms.TextInput(attrs={'placeholder': 'Ej. Liga de Loja'}))
    deporte = _id_obligatorio('Deporte')
    ciudad = forms.CharField(label='Ciudad', max_length=100)
    fecha_fundacion = forms.DateField(label='Fecha de Fundación', required=False,
                                      widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'))

    def __init__(self, *args, deportes=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['deporte'].choices = [('', 'Seleccione un deporte')] + list(deportes)

    def clean_fecha_fundacion(self):
        fecha = self.cleaned_data.get('fecha_fundacion')
        if fecha and fecha > timezone.localdate():
            raise ValidationError('La fecha de fundación no puede ser futura')
        return fecha


# ==================== SEDE ====================

class SedeForm(FormularioBase):
    nombre = forms.CharField(label='Nombre de la Sede', max_length=150,
                             widget=forms.TextInput(attrs={'placeholder': 'Ej. Estadio Reina del Cisne'}))
    direccion = forms.CharField(label='Dirección', max_length=250)
    ciudad = forms.CharField(label='Ciudad', max_length=100)
    capacidad = forms.IntegerField(label='Capacidad', min_value=1, initial=100)
    disponible = forms.BooleanField(label='Disponible', required=False, initial=True)


# ==================== CATEGORÍA ====================

class CategoriaForm(FormularioBase):
    nombre = forms.CharField(label='Nombre de la Categoría', max_length=100,
                             widget=forms.TextInput(attrs={'placeholder': 'Ej. Sub-18, Libre, Senior'}))
    descripcion = forms.CharField(label='Descripción', required=False,
                                  widget=forms.Textarea(attrs={'rows': 3}))
    edad_minima = forms.IntegerField(label='Edad Mínima', min_value=0, max_value=120, required=False)
    edad_maxima = forms.IntegerField(label='Edad Máxima', min_value=0, max_value=120, required=False)

    def clean(self):
        datos = super().clean()
        minima, maxima = datos.get('edad_minima'), datos.get('edad_maxima')
        if minima is not None and maxima is not None and minima > maxima:
            self.add_error('edad_maxima', 'La edad máxima debe ser mayor o igual a la edad mínima')
        return datos


# ==================== ÁRBITRO ====================

class ArbitroForm(FormularioBase):
    nombre = forms.CharField(label='Nombre', max_length=100)
    apellido = forms.CharField(label='Apellido', max_length=100)
    email = forms.EmailField(label='Email', widget=forms.EmailInput(attrs={'placeholder': 'arbitro@correo.com'}))
    licencia = forms.CharField(label='Número de Licencia', max_length=50)
    deporte = _id_obligatorio('Deporte')

    def __init__(self, *args, deportes=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['deporte'].choices = [('', 'Seleccione un deporte')] + list(deportes)

    def clean_email(self):
        return self.cleaned_data['email'].lower()

    def clean_licencia(self):
        return self.cleaned_data['licencia'].upper()


# ==================== INSCRIPCIÓN ====================

class InscripcionForm(FormularioBase):
    participante = _id_obligatorio('Participante')
    numero_inscripcion = forms.CharField(
        label='Número de Inscripción', max_length=50, required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Se genera automáticamente si se deja vacío'}),
    )

    def __init__(self, *args, participantes=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['participante'].choices = [('', 'Seleccione un participante')] + list(participantes)
