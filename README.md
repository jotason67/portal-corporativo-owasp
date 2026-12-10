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

## Cómo Ejecutar la Aplicación (Desarrollo Local en Windows)

### 1. Requisitos previos
- **Python 3.12** instalado (asegúrate de marcar *"Add Python to PATH"* durante la instalación).
- **PostgreSQL 16** (o **PostgreSQL 19**) instalado y en ejecución en `127.0.0.1:5432`.
- **Bootstrap 5.3 offline (si aún no está en `static/vendor/bootstrap/`):**
  ```powershell
  New-Item -ItemType Directory -Force -Path "static\vendor\bootstrap\css", "static\vendor\bootstrap\js" | Out-Null
  Invoke-WebRequest -Uri "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" -OutFile "static\vendor\bootstrap\css\bootstrap.min.css"
  Invoke-WebRequest -Uri "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" -OutFile "static\vendor\bootstrap\js\bootstrap.bundle.min.js"
  ```

### 2. Crear la base de datos e importar el esquema y datos semilla
Ejecuta en PowerShell (o desde **pgAdmin 4** / Query Tool):
```powershell
psql -U postgres -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
psql -U postgres -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
psql -U postgres -d db_corporativa -f database\01_schema.sql
psql -U postgres -d db_corporativa -f database\02_seed.sql
```

### 3. Configurar variables de entorno (opcional)
Por defecto `portal_corporativo/settings.py` ya apunta a `db_corporativa` con el usuario `corp_app`. Si deseas personalizar valores, copia `.env.example` a `.env`:
```powershell
Copy-Item .env.example .env
```

### 4. Crear el entorno virtual e instalar dependencias
```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 5. Ejecutar el servidor de desarrollo
> **Nota:** Las tablas se crean directamente con `database/01_schema.sql` (`managed = False` en `core/models.py`), por lo que no necesitas ejecutar `makemigrations`. Si deseas usar el panel interno `/django-admin/` o sesiones estándar de Django, puedes correr `python manage.py migrate` una sola vez.

```powershell
python manage.py runserver
```

Abre en tu navegador:
- **Portal principal:** http://127.0.0.1:8000/
- **Login:** http://127.0.0.1:8000/login/

---

## Credenciales de Prueba (`02_seed.sql`)

| Usuario | Contraseña | Rol | Correo |
| --- | --- | --- | --- |
| `admin` | `Admin2026!` | `admin` | `admin@corp-lab.local` |
| `cliente1` | `123456` | `user` | `cliente1@corp-lab.local` |
| `cliente2` | `password` | `user` | `cliente2@corp-lab.local` |
| `cliente3` | `qwerty123` | `user` | `cliente3@corp-lab.local` |
| `operador1` | `Operador2026!` | `operador` | `operador1@corp-lab.local` |
| `auditor1` | `Auditor2026!` | `auditor` | `auditor1@corp-lab.local` |

---

## Despliegue en VM Ubuntu Server 22.04.4 LTS (`192.168.100.20`)

1. **Base de datos PostgreSQL 16:**
   ```bash
   sudo -u postgres psql -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
   sudo -u postgres psql -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
   sudo -u postgres psql -d db_corporativa -f database/01_schema.sql
   sudo -u postgres psql -d db_corporativa -f database/02_seed.sql
   ```
2. **Entorno Python 3.12 y archivos estáticos:**
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate
   pip install -r requirements-prod.txt
   python manage.py collectstatic --noinput
   ```
3. **Ejecución con Gunicorn y Nginx:**
   - Copia `deploy/gunicorn.service` a `/etc/systemd/system/gunicorn.service` y habilita el servicio:
     ```bash
     sudo systemctl daemon-reload
     sudo systemctl enable --now gunicorn
     ```
   - Copia `deploy/nginx_portal.conf` a `/etc/nginx/sites-available/portal` y créale enlace simbólico en `sites-enabled`:
     ```bash
     sudo ln -s /etc/nginx/sites-available/portal /etc/nginx/sites-enabled/portal
     sudo nginx -t && sudo systemctl restart nginx
     ```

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
