from django.db import models
from django.contrib.auth.models import User


class Coleccion(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='colecciones')
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']

    def __str__(self):
        return self.nombre

    def documentos_count(self):
        return self.documentos.count()


class Documento(models.Model):
    coleccion = models.ForeignKey(Coleccion, on_delete=models.CASCADE, related_name='documentos')
    nombre = models.CharField(max_length=200)
    archivo = models.FileField(upload_to='documentos/')
    paginas = models.IntegerField(default=0)  # ← NUEVO
    fecha_subida = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre


class Conversacion(models.Model):
    """Historial de conversaciones del usuario"""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversaciones')
    coleccion = models.ForeignKey(Coleccion, on_delete=models.CASCADE, related_name='conversaciones')
    titulo = models.CharField(max_length=300, blank=True)  # Primera pregunta como título
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_actualizacion']

    def __str__(self):
        return self.titulo or f"Conversación {self.id}"

    def mensajes_count(self):
        return self.mensajes.count()


class Mensaje(models.Model):
    """Cada mensaje de una conversación"""
    conversacion = models.ForeignKey(Conversacion, on_delete=models.CASCADE, related_name='mensajes')
    es_usuario = models.BooleanField(default=True)  # True = usuario, False = bot
    contenido = models.TextField()
    fuentes = models.JSONField(default=list, blank=True)  # Lista de documentos citados
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['fecha']

    def __str__(self):
        rol = "Usuario" if self.es_usuario else "Bot"
        return f"{rol}: {self.contenido[:50]}"


class Perfil(models.Model):
    """Perfil extendido del usuario"""
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    api_key_gemini = models.CharField(max_length=300, blank=True, default='')
    preguntas_realizadas = models.IntegerField(default=0)
    chunks_indexados = models.IntegerField(default=0)

    def __str__(self):
        return f"Perfil de {self.usuario.username}"