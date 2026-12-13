from django.contrib import admin
from django.urls import path, include
from libros import views  
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Sistema de autenticación (login / logout)
    path('accounts/', include('django.contrib.auth.urls')),
    
    # Rutas del catálogo y CRUD de libros
    path('', views.lista_libros, name='lista_libros'),
    
    # Ruta para filtrar por categoría
    path('categoria/<str:categoria_nombre>/', views.lista_libros, name='libros_por_categoria'),
    
    path('agregar/', views.agregar_libro, name='agregar_libro'),
    path('editar/<int:pk>/', views.editar_libro, name='editar_libro'),
    path('eliminar/<int:pk>/', views.eliminar_libro, name='eliminar_libro'),
    
    # Configuración y auditoría
    path('configuracion/', views.editar_configuracion, name='editar_configuracion'),
    
    # Ruta para el registro público de usuarios
    path('registro/', views.registrar_usuario, name='registro'),
    
    # --- PERFIL DE USUARIO ---
    path('perfil/', views.perfil_usuario, name='perfil_usuario'),
    path('perfil/editar/', views.editar_mi_perfil, name='editar_mi_perfil'),
    
    # --- MÓDULO DE PRÉSTAMOS ---
    path('prestamos/', views.lista_prestamos, name='lista_prestamos'),
    path('prestamos/nuevo/', views.registrar_prestamo, name='registrar_prestamo'),
    path('prestamos/devolver/<int:pk>/', views.devolver_prestamo, name='devolver_prestamo'),

    # --- PANEL DE ADMINISTRACIÓN DE USUARIOS ---
    path('admin-panel/usuarios/', views.lista_usuarios_admin, name='admin_usuarios'),
    path('admin-panel/usuarios/agregar/', views.agregar_usuario_admin, name='admin_agregar_usuario'),
    path('admin-panel/usuarios/editar/<int:pk>/', views.editar_usuario_admin, name='admin_editar_usuario'),
    path('admin-panel/usuarios/eliminar/<int:pk>/', views.eliminar_usuario_admin, name='admin_eliminar_usuario'),
]

# Configuración para archivos multimedia en modo desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)