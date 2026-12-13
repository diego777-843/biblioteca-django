from django import forms
from django.contrib.auth.models import User
from .models import Libro, ConfiguracionBiblioteca, Prestamo

class LibroForm(forms.ModelForm):
    class Meta:
        model = Libro
        fields = [
            'titulo', 
            'autor', 
            'editorial', 
            'anio_publicacion', 
            'num_paginas', 
            'tipo_pasta', 
            'portada', 
            'categoria'
        ]
        widgets = {
            'categoria': forms.CheckboxSelectMultiple(),
        }

    # Validación personalizada para el número de páginas
    def clean_num_paginas(self):
        paginas = self.cleaned_data.get('num_paginas')
        if paginas is not None and paginas <= 0:
            raise forms.ValidationError("El número de páginas debe ser mayor a 0.")
        return paginas

    # Validación personalizada para el año de publicación
    def clean_anio_publicacion(self):
        anio = self.cleaned_data.get('anio_publicacion')
        if anio is not None:
            if anio < 1000 or anio > 2026:
                raise forms.ValidationError("Por favor, introduce un año de publicación válido (entre 1000 y 2026).")
        return anio

# --- FORMULARIO PARA LA CONFIGURACIÓN ---
class ConfiguracionForm(forms.ModelForm):
    class Meta:
        model = ConfiguracionBiblioteca
        fields = ['nombre_biblioteca', 'foto_logo']

# --- FORMULARIO DE REGISTRO CON TELÉFONO Y CONTRASEÑAS ---
class RegistroForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label="Contraseña")
    confirmar_password = forms.CharField(widget=forms.PasswordInput, label="Confirmar Contraseña")
    telefono = forms.CharField(max_length=15, required=False, label="Número de Celular")

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirmar_password = cleaned_data.get("confirmar_password")

        if password and confirmar_password and password != confirmar_password:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return cleaned_data


# --- FORMULARIO DE PRÉSTAMOS CON VALIDACIÓN DE DISPONIBILIDAD ---
class PrestamoForm(forms.ModelForm):
    class Meta:
        model = Prestamo
        fields = ['libro', 'fecha_devolucion']
        widgets = {
            'libro': forms.Select(attrs={'class': 'form-control'}),
            'fecha_devolucion': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        libro = cleaned_data.get('libro')

        if libro:
            # Comprobamos si el libro ya tiene un préstamo activo (no devuelto)
            prestamo_activo = Prestamo.objects.filter(libro=libro, devuelto=False).exists()
            if prestamo_activo:
                raise forms.ValidationError("Este libro ya se encuentra en préstamo activo y no está disponible.")
        
        return cleaned_data