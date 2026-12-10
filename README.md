# Portal Corporativo de Gestión de Servicios y Facturación (Laboratorio OWASP)

Repositorio base del monolito web desarrollado para el proyecto de **Ciberseguridad - Grupo 9 (UCAB)**, diseñado para alojar de forma orgánica los **10 módulos** y **12 vectores de ataque OWASP Top 10:2025** en un entorno aislado de laboratorio.

> **Advertencia:** Este proyecto contiene vulnerabilidades implementadas **intencionalmente** con fines académicos y de evaluación en laboratorio aislado (`Host-Only`). **No desplegar en producción ni exponer a Internet.**

---

## Stack Tecnológico

- **Lenguaje:** Python 3.12
- **Framework Web:** Django 5.2 LTS (`Django~=5.2.0`)
- **Base de Datos:** PostgreSQL 16 (compatible con PostgreSQL 19 en desarrollo local en Windows), base `db_corporativa`
- **Frontend:** HTML5, CSS3, JavaScript ES6 y **Bootstrap 5.3.3** almacenado localmente en `static/vendor/bootstrap/` (sin dependencia de Internet/CDN)
- **Servidor WSGI / Proxy (VM Ubuntu):** Gunicorn + Nginx

---

## Estructura del Repositorio

```text
├── core/                        # Aplicación principal (modelos, vistas y rutas de los 10 módulos)
├── database/                    # DDL (01_schema.sql), seed (02_seed.sql) y diccionario de BD
├── deploy/                      # Plantillas de Nginx y systemd/Gunicorn para Ubuntu Server
├── portal_corporativo/          # Configuración raíz de Django (settings.py, settings.py.bak, urls.py)
├── static/
│   ├── css/app.css
│   ├── js/app.js
│   └── vendor/bootstrap/        # Bootstrap 5.3.3 CSS y JS locales (offline)
├── templates/                   # Plantillas HTML5 con Bootstrap 5.3
├── .env.example                 # Variables de entorno de ejemplo
├── .gitignore
├── manage.py
├── requirements.txt             # Dependencias desarrollo Windows (psycopg2-binary)
└── requirements-prod.txt        # Dependencias Ubuntu Server (psycopg2)
```

---

## Puesta en Marcha en Desarrollo (Windows)

1. **Instalar Python 3.12** (marcar *"Add Python to PATH"* durante la instalación) y **PostgreSQL 16** (o 19).
2. **Crear la base de datos e importar esquema y datos iniciales:**
   ```powershell
   psql -U postgres -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
   psql -U postgres -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
   psql -U postgres -d db_corporativa -f database\01_schema.sql
   psql -U postgres -d db_corporativa -f database\02_seed.sql
   ```
3. **Crear entorno virtual e instalar dependencias:**
   ```powershell
   py -3.12 -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. **Iniciar servidor de desarrollo:**
   ```powershell
   python manage.py runserver
   ```
   Abrir en el navegador: `http://127.0.0.1:8000/`

---

## Despliegue en VM Ubuntu Server 22.04.4 LTS (192.168.100.20)

1. **Base de datos PostgreSQL 16:**
   ```bash
   sudo -u postgres psql -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
   sudo -u postgres psql -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
   sudo -u postgres psql -d db_corporativa -f database/01_schema.sql
   sudo -u postgres psql -d db_corporativa -f database/02_seed.sql
   ```
2. **Entorno Python 3.12 y estáticos:**
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate
   pip install -r requirements-prod.txt
   python manage.py collectstatic --noinput
   ```
3. **Gunicorn + Nginx:** usar los archivos de referencia en `deploy/gunicorn.service` y `deploy/nginx_portal.conf`.

---

## Mapa de Módulos y Vectores OWASP

| Módulo | Ruta / Vista | Vector(es) |
| --- | --- | --- |
| 1. Acceso e Identidad | `/login/`, `/logout/` | **A07-1** (Fuerza Bruta) y **A07-2** (Session Fixation) |
| 2. Recuperación de Clave | `/recuperar-clave/` | **A07-4** (Token MD5 correo + minuto) |
| 3. API de Facturas | `/facturas/`, `/api/v1/facturas/<id>/` | **A01-1** (IDOR `1001..1050`) |
| 4. Perfil de Usuario | `/perfil/actualizar/` | **A01-4** (Mass Assignment) y **A05-2** (Stored XSS) |
| 5. Buscador de Servicios | `/buscar/?q=` | **A05-1** (SQLi `UNION SELECT`) |
| 6. Importador de Comprobantes | `/importar-url/`, `/internal/metrics/` | **A01-3** (SSRF hacia `127.0.0.1`) |
| 7. Generador de Reportes | `/reportes/preview/` | **A05-4** (SSTI con `Template()`) |
| 8. Panel Administrativo | `/panel-admin/`, `/api/v1/auth/token/` | **A01-2** (Forced Browsing + JWT `verify_signature=False`) |
| 9. Diagnóstico de Red | `/panel-admin/ping/` | **A05-3** (OS Command Injection `shell=True`) |
| 10. Configuración / Servidor | `/settings.py.bak` (`DEBUG = True`) | **A07-3** (Exposición de `SECRET_KEY` y credenciales) |
