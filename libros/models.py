from django.db import models
from django.contrib.auth.models import User

# --- MODELO DE LIBROS (Actualizado con campos de fechas) ---
class Libro(models.Model):
    # Definimos explícitamente que la llave primaria es 'id_ejemplar'
    id = models.AutoField(primary_key=True, db_column='id_ejemplar')
    codigo_inventario = models.CharField(max_length=50, unique=True, null=True, blank=True)
    titulo = models.CharField(max_length=100)
    autor = models.CharField(max_length=100)
    num_paginas = models.IntegerField()
    editorial = models.CharField(max_length=50, null=True, blank=True)
    anio_publicacion = models.IntegerField(null=True, blank=True)
    categoria = models.CharField(max_length=50, null=True, blank=True)
    tipo_pasta = models.CharField(max_length=20, null=True, blank=True)
    portada = models.CharField(max_length=255, null=True, blank=True)
    
    # Nuevos campos de auditoría para fechas
    fecha_alta = models.DateTimeField(blank=True, null=True)
    fecha_edicion = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'ejemplar'  # Tu tabla real en MySQL

    def __str__(self):
        return self.titulo


# --- MODELO DE CATEGORIA ---
class Categoria(models.Model):
    nombre = models.CharField(max_length=50)

    class Meta:
        managed = False
        db_table = 'categoria'

    def __str__(self):
        return self.nombre


# --- MODELO DE CATEGORIA LIBRO ---
class CategoriaLibro(models.Model):
    id = models.AutoField(primary_key=True, db_column='id')
    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, db_column='id_ejemplar')
    categoria = models.ForeignKey(Categoria, on_delete=models.DO_NOTHING, db_column='id_categoria')

    class Meta:
        managed = False
        db_table = 'categoria_libro'


# --- MODELO PARA LA TABLA LEGACY 'usuarios' ---
class Usuario(models.Model):
    id = models.AutoField(primary_key=True)
    clave_usuario = models.CharField(max_length=50, unique=True)
    foto = models.CharField(max_length=255, blank=True, null=True)
    usuario = models.CharField(max_length=50)
    password = models.CharField(max_length=255)
    correo = models.CharField(max_length=100, blank=True, null=True)
    nombre = models.CharField(max_length=60, blank=True, null=True)
    primer_apellido = models.CharField(max_length=60, blank=True, null=True)
    segundo_apellido = models.CharField(max_length=60, blank=True, null=True)
    direccion = models.CharField(max_length=120, blank=True, null=True)
    municipio = models.CharField(max_length=60, blank=True, null=True)
    entidad_federativa = models.CharField(max_length=60, blank=True, null=True)
    estado = models.CharField(max_length=30, blank=True, null=True)
    ultimo_inicio_sesion = models.DateTimeField(blank=True, null=True)
    fecha_alta = models.DateTimeField(blank=True, null=True)
    fecha_edicion = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False  # Django no modificará esta tabla, ya existe en MySQL
        db_table = 'usuarios'

    def __str__(self):
        return self.usuario


# --- MODELO PARA CONFIGURACIÓN Y AUDITORÍA ---
class ConfiguracionBiblioteca(models.Model):
    nombre_biblioteca = models.CharField(max_length=150, default="Biblioteca Digital")
    foto_logo = models.ImageField(upload_to='logos/', blank=True, null=True)
    modificado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre_biblioteca


# --- MODELO DE PRÉSTAMOS (Vinculado a 'usuarios') ---
class Prestamo(models.Model):
    id = models.AutoField(primary_key=True)
    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, db_column='id_ejemplar')
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='usuario_id')
    fecha_prestamo = models.DateField(auto_now_add=True)
    fecha_devolucion = models.DateField()
    devuelto = models.BooleanField(default=False)

    class Meta:
        db_table = 'prestamo'

    def __str__(self):
        return f"Préstamo: {self.libro.titulo} - {self.usuario.usuario}"