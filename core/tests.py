from tempfile import TemporaryDirectory
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings

from .views import extraer_chunks_pdf, extraer_texto_pdf
from .models import Coleccion, Conversacion, Documento, Mensaje, Perfil


class PdfChunkExtractionTests(SimpleTestCase):
    def setUp(self):
        self.pages = [
            SimpleNamespace(extract_text=lambda: "one two three four five"),
            SimpleNamespace(extract_text=lambda: ""),
            SimpleNamespace(extract_text=lambda: "six seven"),
        ]
        self.reader = SimpleNamespace(pages=self.pages)

    @patch("core.views.PdfReader")
    def test_chunks_keep_page_numbers_and_overlap(self, pdf_reader):
        pdf_reader.return_value = self.reader

        chunks = extraer_chunks_pdf(BytesIO(b"pdf"), chunk_size=3, overlap=1)

        self.assertEqual(chunks, [
            ("one two three", 1),
            ("three four five", 1),
            ("five", 1),
            ("six seven", 3),
        ])

    @patch("core.views.PdfReader")
    def test_legacy_function_joins_chunks(self, pdf_reader):
        pdf_reader.return_value = self.reader

        texto = extraer_texto_pdf(BytesIO(b"pdf"))

        self.assertEqual(
            texto,
            "one two three four five\n\nsix seven",
        )

    def test_rejects_chunk_sizes_that_cannot_advance(self):
        with self.assertRaises(ValueError):
            extraer_chunks_pdf(BytesIO(b"pdf"), chunk_size=2, overlap=2)


class AuthenticationFlowTests(TestCase):
    def test_guest_can_open_auth_page_but_not_dashboard(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/login.html")

        dashboard_response = self.client.get("/dashboard/")
        self.assertRedirects(
            dashboard_response,
            "/?next=/dashboard/",
            fetch_redirect_response=False,
        )

    def test_guest_can_register_and_open_dashboard(self):
        response = self.client.post("/", {
            "form_type": "register",
            "username": "test-docuchat",
            "email": "test-docuchat@example.com",
            "first_name": "Test User",
            "password1": "A-strong-test-password-2026",
            "password2": "A-strong-test-password-2026",
        })

        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)
        self.assertTrue(Perfil.objects.filter(usuario__username="test-docuchat").exists())
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)

        logout_response = self.client.get("/logout/")
        self.assertRedirects(logout_response, "/", fetch_redirect_response=False)

    def test_existing_user_can_sign_in_with_email(self):
        User.objects.create_user(
            username="signin-user",
            email="signin@example.com",
            password="A-strong-test-password-2026",
        )

        response = self.client.post("/", {
            "form_type": "login",
            "username": "signin@example.com",
            "password": "A-strong-test-password-2026",
        })

        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)

    @patch("core.views.chroma_client.get_or_create_collection")
    def test_authenticated_chat_renders_collection(self, get_collection):
        user = User.objects.create_user(username="chat-user", password="test-password")
        collection = Coleccion.objects.create(usuario=user, nombre="Prueba")
        self.client.force_login(user)

        response = self.client.get(f"/colecciones/{collection.pk}/chat/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Prueba")
        get_collection.assert_called_once_with(name=f"col_{collection.pk}")

    def test_dashboard_shows_saved_collection_and_document_count(self):
        user = User.objects.create_user(username="library-user", password="test-password")
        collection = Coleccion.objects.create(usuario=user, nombre="Mis apuntes")
        Documento.objects.create(
            coleccion=collection,
            nombre="guia.pdf",
            archivo="documentos/guia.pdf",
            paginas=3,
        )
        self.client.force_login(user)

        response = self.client.get("/dashboard/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mis apuntes")
        self.assertEqual(response.context["colecciones"][0]["documentos_count"], 1)
        self.assertEqual(response.context["total_documentos"], 1)


class SavedContentFlowTests(TestCase):
    @patch("core.views.PdfReader")
    @patch("core.views.client_ia")
    @patch("core.views.chroma_client")
    def test_pdf_upload_saves_collection_document_and_index(
        self, chroma_client, client_ia, pdf_reader
    ):
        user = User.objects.create_user(username="upload-user", password="test-password")
        self.client.force_login(user)

        pdf_reader.return_value.pages = [
            SimpleNamespace(extract_text=lambda: "contenido del documento de prueba")
        ]
        client_ia.models.embed_content.return_value.embeddings = [
            SimpleNamespace(values=[0.1, 0.2])
        ]
        uploaded_pdf = SimpleUploadedFile(
            "guia.pdf",
            b"%PDF-1.4 test content",
            content_type="application/pdf",
        )

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post("/colecciones/nueva/", {
                "nombre": "Colección de prueba",
                "descripcion": "Subida desde una prueba",
                "archivos": [uploaded_pdf],
            })

            self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)
            collection = Coleccion.objects.get(nombre="Colección de prueba")
            document = Documento.objects.get(coleccion=collection)
            profile = Perfil.objects.get(usuario=user)

            self.assertTrue(document.archivo.storage.exists(document.archivo.name))
            self.assertEqual(document.paginas, 1)
            self.assertEqual(profile.chunks_indexados, 1)
            chroma_client.get_or_create_collection.return_value.add.assert_called_once()

    @patch("core.views.client_ia")
    @patch("core.views.chroma_client")
    def test_chat_saves_user_and_assistant_messages(self, chroma_client, client_ia):
        user = User.objects.create_user(username="chat-save-user", password="test-password")
        collection = Coleccion.objects.create(usuario=user, nombre="Colección de chat")
        self.client.force_login(user)

        vector_collection = chroma_client.get_or_create_collection.return_value
        vector_collection.query.return_value = {
            "documents": [["Contenido de referencia"]],
            "metadatas": [[{"documento_nombre": "guia.pdf", "pagina": 2}]],
        }
        client_ia.models.embed_content.return_value.embeddings = [
            SimpleNamespace(values=[0.1, 0.2])
        ]
        client_ia.models.generate_content.return_value.text = "Respuesta de prueba"

        response = self.client.post(
            f"/colecciones/{collection.pk}/chat/",
            {"pregunta": "¿Qué dice el documento?"},
        )

        self.assertEqual(response.status_code, 200)
        conversation = Conversacion.objects.get(usuario=user, coleccion=collection)
        messages = list(Mensaje.objects.filter(conversacion=conversation))
        profile = Perfil.objects.get(usuario=user)

        self.assertEqual(len(messages), 2)
        self.assertTrue(messages[0].es_usuario)
        self.assertEqual(messages[0].contenido, "¿Qué dice el documento?")
        self.assertFalse(messages[1].es_usuario)
        self.assertEqual(messages[1].contenido, "Respuesta de prueba")
        self.assertEqual(messages[1].fuentes[0]["pagina"], 2)
        self.assertEqual(profile.preguntas_realizadas, 1)
