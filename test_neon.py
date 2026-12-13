def main():
    import os

    import django
    from dotenv import load_dotenv

    load_dotenv()
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'docuchat_project.settings')
    django.setup()

    from django.db import connection

    try:
        connection.ensure_connection()
        print("Conectado a Neon PostgreSQL")
        print(f"Host: {connection.settings_dict['HOST']}")
        print(f"DB: {connection.settings_dict['NAME']}")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()