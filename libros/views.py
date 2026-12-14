import uuid
import unicodedata
from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.db.models import Q
from django.core.files.storage import default_storage
from .models import Libro, Categoria, ConfiguracionBiblioteca, Prestamo, Usuario
from .forms import LibroForm, ConfiguracionForm, RegistroForm, PrestamoForm

# 1. LISTAR / BUSCAR Y FILTRAR LIBROS POR CATEGORÍA
CATEGORIAS_FIJAS = ['Novela', 'Ciencia Ficción', 'Fantasía', 'Historia']


def _sin_acentos(texto):
    return ''.join(
        c for c in unicodedata.normalize('NFKD', texto or '')
        if not unicodedata.combining(c)
    )


def _slug_categoria(nombre):
    return _sin_acentos(nombre).lower().replace(' ', '-')


@login_required
def lista_libros(request, categoria_nombre=None):
    query = request.GET.get('q', '')
    libros = Libro.objects.all()
    
    if categoria_nombre:
        # La URL usa un slug ASCII (p. ej. 'ciencia-ficcion'); lo mapeamos al nombre real
        canonica = next(
            (c for c in CATEGORIAS_FIJAS if _slug_categoria(c) == categoria_nombre.lower()),
            categoria_nombre,
        )
        # Coincide aunque la categoría guardada tenga (o no) tildes o mayúsculas
        variantes = {canonica, _sin_acentos(canonica)}
        filtro = Q()
        for variante in variantes:
            filtro |= Q(categoria__iexact=variante)
        libros = libros.filter(filtro)
    elif query:
        libros = libros.filter(
            Q(titulo__icontains=query) |
            Q(autor__icontains=query)
        )
    
    config, created = ConfiguracionBiblioteca.objects.get_or_create(pk=1)
    
    return render(request, 'libros/index.html', {
        'libros': libros, 
        'query': query,
        'categorias': CATEGORIAS_FIJAS,
        'config': config,
        'categoria_activa': categoria_nombre
    })

# 2. EDITAR CONFIGURACIÓN (Solo Administradores)
@login_required
def editar_configuracion(request):
    if not request.user.is_staff:  
        return redirect('lista_libros')
        
    config, created = ConfiguracionBiblioteca.objects.get_or_create(pk=1)
    if request.method == 'POST':
        form = ConfiguracionForm(request.POST, request.FILES, instance=config)
        if form.is_valid():
            conf = form.save(commit=False)
            conf.modificado_por = request.user
            conf.save()
            return redirect('/')
    else:
        form = ConfiguracionForm(instance=config)
    
    return render(request, 'libros/libro_config.html', {'form': form, 'config': config})

# 3. AGREGAR LIBRO (Solo Administradores)
@login_required
def agregar_libro(request):
    if not request.user.is_staff:  
        return redirect('lista_libros')
        
    if request.method == 'POST':
        form = LibroForm(request.POST, request.FILES)
        if form.is_valid():
            libro = form.save(commit=False)
            libro.codigo_inventario = f"INV-{uuid.uuid4().hex[:6].upper()}"
            # Asignamos fecha de alta y edición inicial
            ahora = timezone.now()
            libro.fecha_alta = ahora
            libro.fecha_edicion = ahora
            libro.save()
            form.save_m2m()
            return redirect('/')
    else:
        form = LibroForm()
    return render(request, 'libros/libro_form.html', {'form': form, 'accion': 'Agregar'})

# 4. EDITAR LIBRO (Solo Administradores)
@login_required
def editar_libro(request, pk):
    if not request.user.is_staff:  
        return redirect('lista_libros')
        
    libro = get_object_or_404(Libro, pk=pk)
    if request.method == 'POST':
        form = LibroForm(request.POST, request.FILES, instance=libro)
        if form.is_valid():
            libro_editado = form.save(commit=False)
            # Actualizamos la fecha de última edición
            libro_editado.fecha_edicion = timezone.now()
            libro_editado.save()
            form.save_m2m()
            return redirect('/')
    else:
        form = LibroForm(instance=libro)
        
    return render(request, 'libros/libro_form.html', {'form': form, 'libro': libro, 'accion': 'Editar'})

# 5. BORRAR LIBRO (Solo Administradores)
@login_required
def eliminar_libro(request, pk):
    if not request.user.is_staff:  
        return redirect('lista_libros')
        
    libro = get_object_or_404(Libro, pk=pk)
    prestamos_activos = Prestamo.objects.filter(libro=libro, devuelto=False).count()

    if request.method == 'POST':
        if prestamos_activos > 0:
            return render(request, 'libros/libro_confirm_delete.html', {
                'libro': libro,
                'prestamos_activos': prestamos_activos,
                'error': f"No puedes eliminar '{libro.titulo}' porque tiene {prestamos_activos} préstamo(s) activo(s)."
            })
        libro.delete()
        return redirect('/')

    return render(request, 'libros/libro_confirm_delete.html', {
        'libro': libro,
        'prestamos_activos': prestamos_activos
    })

# 6. REGISTRO DE NUEVOS USUARIOS (Sincronizado con la tabla 'usuarios' de MySQL)
def registrar_usuario(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()

            datos = form.cleaned_data
            foto = datos.get('foto')
            ruta_foto = None
            if foto:
                ruta_foto = default_storage.save(
                    f'usuarios/{uuid.uuid4().hex[:6]}_{foto.name}', foto
                )

            # Sincronizamos y creamos el registro automático en la tabla 'usuarios' de MySQL
            Usuario.objects.get_or_create(
                usuario=user.username,
                defaults={
                    'clave_usuario': f"USR-{uuid.uuid4().hex[:6].upper()}",
                    'password': user.password,
                    'correo': user.email,
                    'nombre': datos.get('nombre') or user.username,
                    'primer_apellido': datos.get('primer_apellido'),
                    'segundo_apellido': datos.get('segundo_apellido'),
                    'direccion': datos.get('direccion'),
                    'municipio': datos.get('municipio'),
                    'entidad_federativa': datos.get('entidad_federativa'),
                    'estado': datos.get('estado'),
                    'foto': ruta_foto,
                    'fecha_alta': timezone.now(),
                }
            )
            
            login(request, user)
            return redirect('lista_libros')
    else:
        form = RegistroForm()
    
    return render(request, 'libros/registro.html', {'form': form})


# ==========================================
# 7. MÓDULO DE PRÉSTAMOS
# ==========================================

@login_required
def lista_prestamos(request):
    # Si es administrador ve todos los préstamos; si es usuario normal, solo los suyos
    if request.user.is_staff:
        prestamos = Prestamo.objects.all()
    else:
        # Filtramos por el usuario de la tabla 'usuarios' correspondiente a la sesión actual
        try:
            usuario_mysql = Usuario.objects.get(usuario=request.user.username)
            prestamos = Prestamo.objects.filter(usuario=usuario_mysql)
        except Usuario.DoesNotExist:
            prestamos = Prestamo.objects.none()
        
    return render(request, 'libros/lista_prestamos.html', {'prestamos': prestamos})

@login_required
def registrar_prestamo(request):
    if request.method == 'POST':
        form = PrestamoForm(request.POST)
        if form.is_valid():
            prestamo = form.save(commit=False)
            
            # Buscamos al usuario en MySQL; si no existe, lo creamos de inmediato al vuelo
            usuario_mysql, created = Usuario.objects.get_or_create(
                usuario=request.user.username,
                defaults={
                    'clave_usuario': f"USR-{uuid.uuid4().hex[:6].upper()}",
                    'password': request.user.password,
                    'correo': request.user.email if request.user.email else f"{request.user.username}@mail.com",
                    'nombre': request.user.username,
                }
            )
            
            # --- REGLA 1: Máximo 5 libros prestados activos por usuario ---
            prestamos_activos_usuario = Prestamo.objects.filter(usuario=usuario_mysql, devuelto=False).count()
            if prestamos_activos_usuario >= 5:
                form.add_error(None, "Has alcanzado el límite máximo de 5 libros prestados activos.")
                return render(request, 'libros/prestamo_form.html', {'form': form})

            # --- REGLA 2: Máximo 2 ejemplares prestados del mismo libro en total ---
            libro_a_prestar = prestamo.libro
            prestamos_del_libro = Prestamo.objects.filter(libro=libro_a_prestar, devuelto=False).count()
            if prestamos_del_libro >= 2:
                form.add_error(None, "Lo sentimos, ya no hay más ejemplares disponibles para préstamo de este título (máximo 2 unidades prestadas a la vez).")
                return render(request, 'libros/prestamo_form.html', {'form': form})

            # --- REGLA 3: Asignación de usuario, fecha actual y límite de 7 días ---
            prestamo.usuario = usuario_mysql
            prestamo.fecha_prestamo = timezone.now()
            prestamo.fecha_devolucion_limite = timezone.now() + timedelta(days=7)
            prestamo.devuelto = False
            
            prestamo.save()
            return redirect('lista_prestamos')
    else:
        form = PrestamoForm()
        
    return render(request, 'libros/prestamo_form.html', {'form': form})

@login_required
def devolver_prestamo(request, pk):
    prestamo = get_object_or_404(Prestamo, pk=pk)
    
    # Validamos que sea el administrador o el dueño del préstamo quien devuelva el libro
    if request.user.is_staff or prestamo.usuario.usuario == request.user.username:
        prestamo.devuelto = True
        prestamo.save()
        
    return redirect('lista_prestamos')


# ==========================================
# 8. PANEL DE ADMINISTRACIÓN DE USUARIOS
# ==========================================

@login_required
def lista_usuarios_admin(request):
    if not request.user.is_staff:
        return redirect('lista_libros')
    
    usuarios = Usuario.objects.all()
    return render(request, 'libros/admin_usuarios.html', {'usuarios': usuarios})

@login_required
def agregar_usuario_admin(request):
    if not request.user.is_staff:
        return redirect('lista_libros')
        
    if request.method == 'POST':
        nuevo_usuario = Usuario(
            clave_usuario=f"USR-{uuid.uuid4().hex[:6].upper()}",
            usuario=request.POST.get('usuario'),
            password=request.POST.get('password'),
            correo=request.POST.get('correo'),
            nombre=request.POST.get('nombre'),
            primer_apellido=request.POST.get('primer_apellido'),
            segundo_apellido=request.POST.get('segundo_apellido'),
            direccion=request.POST.get('direccion'),
            municipio=request.POST.get('municipio'),
            entidad_federativa=request.POST.get('entidad_federativa'),
            estado=request.POST.get('estado'),
            fecha_alta=timezone.now(),
            fecha_edicion=timezone.now()
        )
        if 'foto' in request.FILES:
            imagen = request.FILES['foto']
            nuevo_usuario.foto = default_storage.save(f'usuarios/{uuid.uuid4().hex[:6]}_{imagen.name}', imagen)
            
        nuevo_usuario.save()
        return redirect('admin_usuarios')
        
    return render(request, 'libros/admin_usuario_form.html', {'accion': 'Agregar'})

@login_required
def editar_usuario_admin(request, pk):
    if not request.user.is_staff:
        return redirect('lista_libros')
        
    usuario_mysql = get_object_or_404(Usuario, pk=pk)
    
    if request.method == 'POST':
        usuario_mysql.usuario = request.POST.get('usuario')
        usuario_mysql.password = request.POST.get('password')
        usuario_mysql.correo = request.POST.get('correo')
        usuario_mysql.nombre = request.POST.get('nombre')
        usuario_mysql.primer_apellido = request.POST.get('primer_apellido')
        usuario_mysql.segundo_apellido = request.POST.get('segundo_apellido')
        usuario_mysql.direccion = request.POST.get('direccion')
        usuario_mysql.municipio = request.POST.get('municipio')
        usuario_mysql.entidad_federativa = request.POST.get('entidad_federativa')
        usuario_mysql.estado = request.POST.get('estado')
        
        if 'foto' in request.FILES:
            imagen = request.FILES['foto']
            usuario_mysql.foto = default_storage.save(f'usuarios/{uuid.uuid4().hex[:6]}_{imagen.name}', imagen)
            
        usuario_mysql.fecha_edicion = timezone.now()
        usuario_mysql.save()
        return redirect('admin_usuarios')
        
    return render(request, 'libros/admin_usuario_form.html', {'usuario_mysql': usuario_mysql, 'accion': 'Editar'})

@login_required
def eliminar_usuario_admin(request, pk):
    if not request.user.is_staff:
        return redirect('lista_libros')
        
    usuario_mysql = get_object_or_404(Usuario, pk=pk)
    if request.method == 'POST':
        usuario_mysql.delete()
        return redirect('admin_usuarios')
        
    return render(request, 'libros/admin_usuario_confirm_delete.html', {'usuario_mysql': usuario_mysql})


# ==========================================
# 9. PERFIL DE USUARIO
# ==========================================

@login_required
def perfil_usuario(request):
    try:
        usuario_mysql = Usuario.objects.get(usuario=request.user.username)
    except Usuario.DoesNotExist:
        usuario_mysql = None
        
    return render(request, 'libros/perfil.html', {
        'usuario_mysql': usuario_mysql,
        'media_url': settings.MEDIA_URL
    })

@login_required
def editar_mi_perfil(request):
    try:
        usuario_mysql = Usuario.objects.get(usuario=request.user.username)
    except Usuario.DoesNotExist:
        return redirect('lista_libros')

    if request.method == 'POST':
        usuario_mysql.nombre = request.POST.get('nombre')
        usuario_mysql.primer_apellido = request.POST.get('primer_apellido', '')
        usuario_mysql.segundo_apellido = request.POST.get('segundo_apellido', '')
        usuario_mysql.correo = request.POST.get('correo')
        usuario_mysql.direccion = request.POST.get('direccion', '')
        usuario_mysql.municipio = request.POST.get('municipio', '')
        usuario_mysql.entidad_federativa = request.POST.get('entidad_federativa', '')
        usuario_mysql.estado = request.POST.get('estado', '')
        
        # Guardamos físicamente la foto usando default_storage y la asignamos a MySQL
        if 'foto' in request.FILES:
            imagen = request.FILES['foto']
            ruta_guardada = default_storage.save(f'usuarios/{uuid.uuid4().hex[:6]}_{imagen.name}', imagen)
            usuario_mysql.foto = ruta_guardada
            
        usuario_mysql.fecha_edicion = timezone.now()
        usuario_mysql.save()
        return redirect('perfil_usuario')

    return render(request, 'libros/editar_mi_perfil.html', {'usuario_mysql': usuario_mysql})