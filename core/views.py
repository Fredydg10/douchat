import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pypdf import PdfReader
import chromadb
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.conf import settings
from django.db.models import Count
from .models import Coleccion, Documento, Conversacion, Mensaje, Perfil

load_dotenv()
client_ia = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

chroma_client = chromadb.PersistentClient(path=os.path.join(settings.BASE_DIR, 'chroma_db'))

from .forms import LoginForm, RegisterForm


def auth_view(request):
    """Página de inicio: login + registro en tabs"""
    # Si ya está logueado, ir directo al dashboard
    if request.user.is_authenticated:
        return redirect('dashboard')

    login_form = LoginForm()
    register_form = RegisterForm()
    tab_activo = 'login'
    login_error = None
    register_error = None

    if request.method == 'POST':
        form_type = request.POST.get('form_type', 'login')

        if form_type == 'login':
            login_form = LoginForm(request, data=request.POST)
            if login_form.is_valid():
                user = login_form.get_user()
                login(request, user)
                return redirect('dashboard')
            else:
                tab_activo = 'login'
                # Si hay errores, mantener el tab de login
        else:
            register_form = RegisterForm(request.POST)
            if register_form.is_valid():
                user = register_form.save()
                # Crear perfil automáticamente
                Perfil.objects.create(usuario=user)
                login(request, user, backend='core.backends.EmailBackend')
                return redirect('dashboard')
            else:
                tab_activo = 'register'

    return render(request, 'core/login.html', {
        'login_form': login_form,
        'register_form': register_form,
        'tab_activo': tab_activo,
    })

def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    colecciones = Coleccion.objects.filter(usuario=request.user).annotate(
        documentos_count=Count('documentos')
    )
    colecciones_data = [{
        'id': col.id, 'nombre': col.nombre, 'descripcion': col.descripcion,
        'fecha_creacion': col.fecha_creacion, 'documentos_count': col.documentos_count,
    } for col in colecciones]
    return render(request, 'core/dashboard.html', {
        'colecciones': colecciones_data,
        'total_documentos': sum(col['documentos_count'] for col in colecciones_data),
    })


@login_required
def nueva_coleccion(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        archivos = request.FILES.getlist('archivos')

        if not nombre or not archivos:
            return render(request, 'core/nueva_coleccion.html', {'error': 'Nombre y al menos 1 PDF son obligatorios'})

        coleccion = Coleccion.objects.create(usuario=request.user, nombre=nombre, descripcion=descripcion)
        chroma_col = chroma_client.get_or_create_collection(name=f"col_{coleccion.id}")

        todos_chunks = []
        todos_ids = []
        todos_metadatas = []

        for archivo in archivos:
            if not archivo.name.lower().endswith('.pdf'):
                continue

            # Extraer texto CON número de página
            chunks_con_paginas = extraer_chunks_pdf(archivo, chunk_size=300, overlap=50)
            total_paginas = len(set(p for _, p in chunks_con_paginas))

            doc = Documento.objects.create(
                coleccion=coleccion,
                nombre=archivo.name,
                archivo=archivo,
                paginas=total_paginas
            )

            for i, (chunk, pagina) in enumerate(chunks_con_paginas):
                todos_chunks.append(chunk)
                todos_ids.append(f"doc{doc.id}_chunk{i}")
                todos_metadatas.append({
                    'documento_id': doc.id,
                    'documento_nombre': archivo.name,
                    'pagina': pagina,  # ← GUARDAMOS LA PÁGINA
                })

        # Actualizar contador de chunks en el perfil
        perfil, _ = Perfil.objects.get_or_create(usuario=request.user)
        perfil.chunks_indexados += len(todos_chunks)
        perfil.save()

        # Generar embeddings en lotes
        if todos_chunks:
            for i in range(0, len(todos_chunks), 50):
                lote = todos_chunks[i:i+50]
                resultado = client_ia.models.embed_content(
                    model="gemini-embedding-001",
                    contents=lote,
                    config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT")
                )
                embeddings = [emb.values for emb in resultado.embeddings]
                chroma_col.add(
                    embeddings=embeddings,
                    documents=lote,
                    metadatas=todos_metadatas[i:i+50],
                    ids=todos_ids[i:i+50],
                )

        return redirect('dashboard')

    return render(request, 'core/nueva_coleccion.html')


@login_required
def chat_coleccion(request, coleccion_id):
    coleccion = get_object_or_404(Coleccion, id=coleccion_id, usuario=request.user)
    documentos = coleccion.documentos.all()
    chroma_col = chroma_client.get_or_create_collection(name=f"col_{coleccion.id}")

    respuesta_texto = None
    fuentes = []
    pregunta_actual = ''

    if request.method == 'POST':
        pregunta = request.POST.get('pregunta', '').strip()
        pregunta_actual = pregunta

        if pregunta:
            # Crear o recuperar conversación
            conversacion, _ = Conversacion.objects.get_or_create(
                usuario=request.user,
                coleccion=coleccion,
                defaults={'titulo': pregunta[:100]}
            )

            # Guardar mensaje del usuario
            Mensaje.objects.create(conversacion=conversacion, es_usuario=True, contenido=pregunta)

            # 1. Embedding de la pregunta
            resp_query = client_ia.models.embed_content(
                model="gemini-embedding-001",
                contents=pregunta,
                config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY")
            )
            query_emb = resp_query.embeddings[0].values

            # 2. Retrieval
            resultados = chroma_col.query(query_embeddings=[query_emb], n_results=3)
            contexto = "\n\n---\n\n".join(resultados['documents'][0])
            fuentes = [
                {
                    'nombre': m.get('documento_nombre', 'Desconocido'),
                    'pagina': m.get('pagina', None)
                }
                for m in resultados['metadatas'][0]
            ]

            # 3. Generation
            prompt = f"""Eres un asistente experto. Responde basándote SOLO en el contexto.
Si no está en el contexto, di "No encontré esa información en los documentos".

CONTEXTO:
{contexto}

PREGUNTA: {pregunta}

RESPUESTA:"""

            respuesta = client_ia.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=500)
            )
            respuesta_texto = respuesta.text

            # Guardar respuesta del bot con fuentes
            Mensaje.objects.create(
                conversacion=conversacion,
                es_usuario=False,
                contenido=respuesta_texto,
                fuentes=fuentes
            )

            # Actualizar contador de preguntas
            perfil, _ = Perfil.objects.get_or_create(usuario=request.user)
            perfil.preguntas_realizadas += 1
            perfil.save()

    # Cargar mensajes de la conversación más reciente
    conversacion_actual = Conversacion.objects.filter(
        usuario=request.user, coleccion=coleccion
    ).order_by('-fecha_actualizacion').first()
    mensajes = conversacion_actual.mensajes.all() if conversacion_actual else []

    return render(request, 'core/chat.html', {
        'coleccion': coleccion,
        'documentos': documentos,
        'respuesta': respuesta_texto,
        'fuentes': fuentes,
        'pregunta_actual': pregunta_actual,
        'mensajes': mensajes,
    })


@login_required
def historial(request):
    """Ver historial de conversaciones"""
    conversaciones = Conversacion.objects.filter(usuario=request.user).select_related('coleccion')
    return render(request, 'core/historial.html', {'conversaciones': conversaciones})


@login_required
def eliminar_conversacion(request, conversacion_id):
    if request.method == 'POST':
        conversacion = get_object_or_404(Conversacion, id=conversacion_id, usuario=request.user)
        conversacion.delete()
    return redirect('historial')


@login_required
def perfil(request):
    """Ver y editar perfil"""
    perfil_obj, _ = Perfil.objects.get_or_create(usuario=request.user)

    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion == 'datos':
            # Actualizar nombre y email
            nombre = request.POST.get('nombre', '').strip()
            email = request.POST.get('email', '').strip()
            if nombre:
                request.user.first_name = nombre
                request.user.save()
            if email:
                request.user.email = email
                request.user.save()

        elif accion == 'password':
            password_actual = request.POST.get('password_actual', '')
            password_nueva = request.POST.get('password_nueva', '')
            password_confirm = request.POST.get('password_confirm', '')

            if request.user.check_password(password_actual):
                if password_nueva == password_confirm and len(password_nueva) >= 8:
                    request.user.set_password(password_nueva)
                    request.user.save()
                    login(request, request.user)  # Re-login con nueva password
                    return redirect('perfil')

        elif accion == 'api_key':
            api_key = request.POST.get('api_key', '').strip()
            perfil_obj.api_key_gemini = api_key
            perfil_obj.save()

    return render(request, 'core/perfil.html', {'perfil_obj': perfil_obj})


@login_required
def eliminar_coleccion(request, coleccion_id):
    if request.method == 'POST':
        coleccion = get_object_or_404(Coleccion, id=coleccion_id, usuario=request.user)
        try:
            chroma_client.delete_collection(name=f"col_{coleccion.id}")
        except:
            pass
        coleccion.delete()
    return redirect('dashboard')


# ============================================
# Funciones auxiliares
# ============================================
def extraer_chunks_pdf(archivo, chunk_size=300, overlap=50):
    """Extrae chunks de un PDF y conserva el número de página de cada uno."""
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("chunk_size debe ser positivo y overlap debe estar entre 0 y chunk_size - 1")

    try:
        archivo.seek(0)
        reader = PdfReader(archivo)
        chunks_con_paginas = []

        for page_num, page in enumerate(reader.pages, start=1):
            texto_pagina = page.extract_text() or ""
            if not texto_pagina.strip():
                continue

            palabras = texto_pagina.split()
            i = 0
            while i < len(palabras):
                chunk = " ".join(palabras[i:i + chunk_size])
                if chunk.strip():
                    chunks_con_paginas.append((chunk, page_num))
                i += chunk_size - overlap

        return chunks_con_paginas
    except Exception as e:
        return [(f"Error al leer PDF: {e}", 1)]


def extraer_texto_pdf(archivo):
    """Compatibilidad con código que espera el texto completo como una cadena."""
    chunks = extraer_chunks_pdf(archivo)
    return "\n\n".join(chunk for chunk, _ in chunks)


def chunk_texto(texto, chunk_size=300, overlap=50):
    palabras = texto.split()
    chunks = []
    i = 0
    while i < len(palabras):
        chunk = " ".join(palabras[i:i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
        i += chunk_size - overlap
    return chunks