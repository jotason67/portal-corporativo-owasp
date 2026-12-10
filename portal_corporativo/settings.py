"""
Configuración principal de Django 5.2 LTS para el Portal Corporativo (Laboratorio OWASP).
Conectado a PostgreSQL (db_corporativa).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# A07-3: Clave expuesta intencionalmente para el entorno de laboratorio
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-lab9-ucab-ciber-2026-clave-secreta-expuesta'
)

# A07-3: DEBUG = True habilitado para exposición de trazas en laboratorio
DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('1', 'true', 'yes')

ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    # Nota de laboratorio: CsrfViewMiddleware activo por defecto;
    # las vistas API o de pruebas específicas pueden usar @csrf_exempt si el equipo lo requiere.
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    # Nota A07: XFrameOptionsMiddleware deshabilitado o permisivo en laboratorio
]

ROOT_URLCONF = 'portal_corporativo.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'portal_corporativo.wsgi.application'
ASGI_APPLICATION = 'portal_corporativo.asgi.application'

# Base de datos PostgreSQL 16 (compatible con PostgreSQL 19 en desarrollo local)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'db_corporativa'),
        'USER': os.environ.get('DB_USER', 'corp_app'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'CorpLab2026!'),
        'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
        'PORT': os.environ.get('DB_PORT', '5432'),
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'es-ve'
TIME_ZONE = 'America/Caracas'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Configuración de sesiones (laboratorio A07-2)
SESSION_COOKIE_HTTPONLY = False
SESSION_COOKIE_SAMESITE = 'Lax'
JWT_SECRET = os.environ.get('JWT_SECRET', 'corp_jwt_secret_lab9_2026')
