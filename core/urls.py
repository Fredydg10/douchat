from django.urls import path
from . import views

urlpatterns = [
    # Página de inicio = login/registro
    path('', views.auth_view, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('colecciones/nueva/', views.nueva_coleccion, name='nueva_coleccion'),
    path('colecciones/<int:coleccion_id>/chat/', views.chat_coleccion, name='chat_coleccion'),
    path('colecciones/<int:coleccion_id>/eliminar/', views.eliminar_coleccion, name='eliminar_coleccion'),
    path('historial/', views.historial, name='historial'),
    path('historial/<int:conversacion_id>/eliminar/', views.eliminar_conversacion, name='eliminar_conversacion'),
    path('perfil/', views.perfil, name='perfil'),
]