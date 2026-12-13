
# 🤖 DocuChat RAG

**Pregúntale a tus documentos PDF con IA.** Sube tus apuntes, manuales o contratos y obtén respuestas instantáneas con citas exactas de página.

![Status](https://img.shields.io/badge/Status-En_desarrollo-yellow)
![Python](https://img.shields.io/badge/Python-3.14-blue)
![Django](https://img.shields.io/badge/Django-5.0-green)
![AI](https://img.shields.io/badge/AI-Gemini_3.5_Flash-orange)

---

## 🎯 ¿Qué es DocuChat?

DocuChat es un sistema **RAG (Retrieval Augmented Generation)** que permite a los usuarios subir documentos PDF y hacerles preguntas en lenguaje natural. La IA responde basándose **exclusivamente** en el contenido de los documentos, citando la fuente exacta (archivo + página).

**Casos de uso:**
- 📚 Estudiantes: consulta apuntes y libros
- 📑 Profesionales: revisa contratos y manuales
- 🔬 Investigadores: analiza papers académicos
- 🏢 Empresas: consulta documentación interna

---

## ✨ Características

### 🔐 Autenticación
- Registro e inicio de sesión por email
- Perfiles de usuario independientes
- Sesiones seguras con Django Auth

### 📁 Gestión de colecciones
- Crear colecciones temáticas (ej: "Sistemas Distribuidos")
- Subir múltiples PDFs por colección
- Indexación automática con embeddings vectoriales
- Estado en tiempo real (procesando/listo/error)

### 💬 Chat RAG
- Interfaz de chat moderna (estilo ChatGPT)
- Respuestas con **citas de fuentes** (PDF + página exacta)
- Historial de conversaciones persistente
- Sugerencias de preguntas
- Prevención de alucinaciones (solo responde con el contexto)

### 📊 Dashboard y métricas
- Panel de control con todas las colecciones
- Historial de conversaciones reanudables
- Perfil con estadísticas de uso
- Configuración de API key personalizada

### 🔒 Seguridad
- Defensa contra prompt injection
- System prompts robustos
- Validación de inputs
- Aislamiento de datos por usuario

---

## 🛠️ Stack tecnológico

| Capa | Tecnología |
|------|-----------|
| **Backend** | Django 5.0 |
| **LLM** | Google Gemini 3.5 Flash |
| **Embeddings** | Gemini Embedding 001 |
| **Vector DB** | ChromaDB |
| **Base de datos** | PostgreSQL (Neon) / SQLite (dev) |
| **Frontend** | Django Templates + Tailwind CSS |
| **Extracción PDF** | PyPDF |
| **Autenticación** | Django Auth + Email Backend |

---

## 📁 Estructura del proyecto

```
docuchat/
├── docuchat_project/
│   ├── settings.py          # Configuración Django
│   ├── urls.py              # Rutas principales
│   └── wsgi.py              # WSGI para producción
├── core/
│   ├── models.py            # Coleccion, Documento, Conversacion, Mensaje, Perfil
│   ├── views.py             # Lógica de vistas + RAG
│   ├── forms.py             # Formularios de auth
│   ├── backends.py          # Auth por email
│   ├── urls.py              # Rutas de la app
│   └── templates/core/
│       ├── login.html       # Login + Registro (tabs)
│       ├── landing.html     # Página de inicio
│       ├── dashboard.html   # Panel de colecciones
│       ├── nueva_coleccion.html  # Subir PDFs
│       ├── chat.html        # Chat RAG ⭐
│       ├── historial.html   # Conversaciones pasadas
│       └── perfil.html      # Configuración
├── media/                   # PDFs subidos
├── chroma_db/               # Base vectorial
├── staticfiles/             # Archivos estáticos
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── Procfile
├── runtime.txt
└── README.md
```

---

## 🚀 Instalación local

### 1. Clonar el repositorio

```bash
git clone https://github.com/TU_USUARIO/docuchat.git
cd docuchat
```

### 2. Crear entorno virtual

```bash
# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

Crea un archivo `.env` en la raíz:

```env
DJANGO_SECRET_KEY=tu_secret_key_aqui
DJANGO_DEBUG=True
GEMINI_API_KEY=tu_api_key_de_google
DATABASE_URL=sqlite:///db.sqlite3
CHROMA_DB_PATH=./chroma_db
```

**Obtener API Key de Gemini:**
- Ve a [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
- Crea una API key gratuita

### 5. Migrar la base de datos

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Crear superusuario (opcional)

```bash
python manage.py createsuperuser
```

### 7. Ejecutar el servidor

```bash
python manage.py runserver
```

Abre tu navegador en: **http://127.0.0.1:8000**

---

## 🐳 Despliegue con Docker

### Construir y levantar

```bash
docker compose up -d --build
```

### Ver logs

```bash
docker compose logs -f web
```

### Detener

```bash
docker compose down
```

---

## ☁️ Despliegue en producción (Oracle Cloud)

DocuChat está diseñado para desplegarse en **Oracle Cloud Always Free** (24GB RAM, 200GB disco, gratis para siempre).

### Requisitos
- Cuenta en Oracle Cloud (requiere tarjeta para verificación, sin cobro)
- Instancia ARM con Ubuntu 22.04
- Docker instalado en el servidor

### Pasos rápidos

```bash
# En el servidor
git clone https://github.com/TU_USUARIO/docuchat.git
cd docuchat
cp .env.production.example .env.production
# Editar .env.production con tus valores
docker compose --env-file .env.production up -d --build
```

### Abrir puertos
- Security List de Oracle: permitir puertos 80 y 443
- Firewall interno: `sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT`

---

## 🧠 Cómo funciona el RAG

```
┌─────────────────────────────────────────────────────────┐
│  Usuario sube PDFs                                        │
└────────────────────┬────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────┐
│  1. Extracción de texto (PyPDF)                          │
│     - Divide por páginas                                 │
│     - Chunking (300 palabras, 50 de overlap)             │
└────────────────────┬────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────┐
│  2. Embeddings (Gemini Embedding 001)                    │
│     - Cada chunk → vector de 3072 dimensiones            │
│     - Guardado en ChromaDB                               │
└────────────────────┬────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────┐
│  3. Usuario hace una pregunta                            │
└────────────────────┬────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────┐
│  4. Retrieval                                            │
│     - Embedding de la pregunta                           │
│     - Búsqueda por similitud coseno en ChromaDB          │
│     - Top 3 chunks más relevantes                        │
└────────────────────┬────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────┐
│  5. Generation (Gemini 3.5 Flash)                        │
│     - Prompt: "Responde SOLO con este contexto..."       │
│     - Respuesta + citas de fuentes                       │
└─────────────────────────────────────────────────────────┘
```

---

## 📊 Roadmap del proyecto

### ✅ Completado
- [x] Autenticación con email
- [x] Dashboard de colecciones
- [x] Subida de PDFs con drag & drop
- [x] Indexación con embeddings
- [x] Chat RAG con citas
- [x] Historial de conversaciones
- [x] Perfil y configuración
- [x] Seguridad contra prompt injection
- [x] Docker para producción

### 🚧 Pendiente
- [ ] Streaming en respuestas del chat
- [ ] Soporte para más formatos (DOCX, TXT)
- [ ] Búsqueda híbrida (vector + keyword)
- [ ] Analíticas de uso
- [ ] Dominio personalizado + HTTPS
- [ ] Backup automático

---

## 🧪 Testing

```bash
# Tests de Django
python manage.py test core

# Verificar conexión a la base de datos
python manage.py dbshell
```

---

## 📝 Licencia

Este proyecto es de código abierto bajo la licencia MIT. Siéntete libre de usarlo, modificarlo y distribuirlo.

---

## 👤 Autor

**Fredy Villarreal**
- GitHub: [@Fredydg10](https://github.com/Fredydg10)
- Proyecto construido como parte del roadmap de AI Engineer (28 días)

---

## 🙏 Agradecimientos

- [Google AI Studio](https://aistudio.google.com) por la API de Gemini
- [ChromaDB](https://www.trychroma.com) por la base de datos vectorial
- [roadmap.sh](https://roadmap.sh/ai-engineer) por el roadmap de AI Engineer


**🤖 DocuChat RAG**

*Pregúntale a tus documentos con IA*


## 📋 Resumen

**Para apagar el servidor:** `Ctrl + C` en la terminal de VSCode.

**Para el README:** Copia todo el contenido de arriba y pégalo en tu archivo `README.md` del repo `docuchat`. Reemplaza `TU_USUARIO` con tu usuario de GitHub.

Cuando quieras retomar el proyecto, me buscas y seguimos con el deploy en Oracle o las features pendientes. ¡Éxitos bro! 🚀
