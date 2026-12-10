# Portal Corporativo de Gestión de Servicios y Facturación (Laboratorio OWASP)

Repositorio base del monolito web desarrollado para el proyecto de **Ciberseguridad - Grupo 9 (UCAB)**, diseñado para alojar de forma orgánica los **10 módulos** y **12 vectores de ataque OWASP Top 10:2025** en un entorno aislado de laboratorio.

> **Entorno Objetivo de Despliegue:** Esta aplicación **debe ser desplegada en Ubuntu Server (22.04.4 LTS, 64 bits)** sobre la red aislada del laboratorio (`192.168.100.20/24`), usando **PostgreSQL 16**, **Gunicorn** y **Nginx**. El uso en Windows es únicamente opcional para desarrollo y pruebas locales.
>
> **Advertencia:** Este proyecto contiene vulnerabilidades implementadas **intencionalmente** con fines académicos y de evaluación en laboratorio aislado (`Host-Only`). **No exponer a Internet ni usar en producción real.**

---

## Stack Tecnológico

- **Sistema Operativo de Despliegue:** Ubuntu Server 22.04.4 LTS (64 bits, headless)
- **Lenguaje:** Python 3.12
- **Framework Web:** Django 5.2 LTS (`Django~=5.2.0`)
- **Base de Datos:** PostgreSQL 16 (`db_corporativa`)
- **Frontend:** HTML5, CSS3, JavaScript ES6 y **Bootstrap 5.3.3** almacenado localmente en `static/vendor/bootstrap/` (sin dependencia de Internet/CDN durante las pruebas en red aislada)
- **Servidor WSGI y Proxy Reverso:** Gunicorn + Nginx

---

## Dependencias Necesarias (Ubuntu Server)

### 1. Paquetes del sistema operativo (`apt`)
Necesarios para compilar el conector `psycopg2`, ejecutar Python 3.12, levantar PostgreSQL 16 y servir la aplicación detrás de Nginx:

- `python3.12`, `python3.12-venv`, `python3.12-dev` (intérprete y entornos virtuales)
- `build-essential`, `gcc`, `libpq-dev` (dependencias de compilación para `psycopg2`)
- `postgresql`, `postgresql-contrib` (motor PostgreSQL 16)
- `nginx` (proxy inverso y servidor de archivos estáticos en puerto `80`)
- `git`, `curl` (clonado del repositorio y descarga/verificación)

### 2. Librerías de Python (`requirements-prod.txt`)
- `Django~=5.2.0` — Framework web y motor de plantillas (DTL).
- `psycopg2` — Conector PostgreSQL para Ubuntu Server (compilado contra `libpq-dev`).
- `PyJWT` — Emisión y validación vulnerable de tokens JWT (`verify_signature=False`, módulo A01-2).
- `requests` — Peticiones HTTP salientes en `/importar-url/` (módulo A01-3 SSRF).
- `gunicorn` — Servidor WSGI que ejecuta Django en `127.0.0.1:8000`.

*(En caso de desarrollo local en Windows, se utiliza `requirements.txt`, que reemplaza `psycopg2` por `psycopg2-binary`.)*

---

## Despliegue y Ejecución en Ubuntu Server 22.04.4 LTS

### 1. Instalar dependencias del sistema
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y software-properties-common git curl build-essential libpq-dev postgresql postgresql-contrib nginx
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3.12-dev
```

### 2. Clonar el repositorio en `/opt/portal-corporativo`
```bash
sudo mkdir -p /opt/portal-corporativo
sudo chown -R $USER:$USER /opt/portal-corporativo
git clone https://github.com/jotason67/portal-corporativo-owasp.git /opt/portal-corporativo
cd /opt/portal-corporativo
```

### 3. Descargar Bootstrap 5.3 para modo offline (antes de desconectar Internet)
```bash
mkdir -p static/vendor/bootstrap/css static/vendor/bootstrap/js
curl -L https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css -o static/vendor/bootstrap/css/bootstrap.min.css
curl -L https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js -o static/vendor/bootstrap/js/bootstrap.bundle.min.js
```

### 4. Configurar PostgreSQL 16 (`db_corporativa`)
```bash
sudo systemctl enable --now postgresql
sudo -u postgres psql -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
sudo -u postgres psql -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
sudo -u postgres psql -d db_corporativa -f database/01_schema.sql
sudo -u postgres psql -d db_corporativa -f database/02_seed.sql
```

### 5. Crear entorno virtual, instalar librerías Python y recolectar estáticos
```bash
python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements-prod.txt
cp .env.example .env
python manage.py collectstatic --noinput
```

> **Nota sobre migraciones:** Las 12 tablas del negocio (`roles`, `usuarios`, `sesiones`, `facturas`, `auditoria`, etc.) se crean con `database/01_schema.sql` (`managed = False` en `core/models.py`). Si deseas habilitar las tablas internas de Django (`/django-admin/` o `django_session`), ejecuta `python manage.py migrate` una vez.

### 6. Ejecución de la aplicación

#### Opción A: Ejecución en servicio permanente (Gunicorn + Nginx — Modo Laboratorio)
1. Ajusta permisos para el usuario del servicio web (`www-data`):
   ```bash
   sudo chown -R www-data:www-data /opt/portal-corporativo
   ```
2. Instala el servicio de Gunicorn (`deploy/gunicorn.service`):
   ```bash
   sudo cp deploy/gunicorn.service /etc/systemd/system/gunicorn.service
   sudo systemctl daemon-reload
   sudo systemctl enable --now gunicorn
   sudo systemctl status gunicorn
   ```
3. Configura Nginx (`deploy/nginx_portal.conf`):
   ```bash
   sudo cp deploy/nginx_portal.conf /etc/nginx/sites-available/portal
   sudo ln -sf /etc/nginx/sites-available/portal /etc/nginx/sites-enabled/portal
   sudo rm -f /etc/nginx/sites-enabled/default
   sudo nginx -t && sudo systemctl restart nginx
   ```
4. Verifica que responde en el puerto `80` (o `192.168.100.20`):
   ```bash
   curl -I http://127.0.0.1/
   ```
5. Para revisar logs de ejecución en Ubuntu:
   ```bash
   sudo journalctl -u gunicorn -f
   ```

#### Opción B: Ejecución rápida de pruebas manuales
```bash
cd /opt/portal-corporativo
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

---

## Ejecución Opcional en Desarrollo Local (Windows)

### Opción rápida (un solo comando)
Si ya tienes **Python 3.12** y **PostgreSQL (16 o 19)** instalados, ejecuta en PowerShell dentro de la carpeta del proyecto:
```powershell
.\run_windows.ps1
```
Este script crea el `venv`, instala `requirements.txt`, crea el rol `corp_app` y la BD `db_corporativa` (importando `01_schema.sql` y `02_seed.sql`), ejecuta `python manage.py migrate` para las sesiones internas de Django y arranca el servidor en `http://127.0.0.1:8000/`.

*(Si PowerShell bloquea la ejecución de scripts por primera vez, ejecuta antes `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)*

### Opción manual paso a paso
1. Instala **Python 3.12** (marca *"Add Python to PATH"*) y **PostgreSQL 16** (o 19).
2. Crea la base de datos e importa `database/01_schema.sql` y `database/02_seed.sql`:
   ```powershell
   psql -U postgres -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
   psql -U postgres -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
   psql -U postgres -d db_corporativa -f database\01_schema.sql
   psql -U postgres -d db_corporativa -f database\02_seed.sql
   ```
3. Instala dependencias, aplica migraciones de sesiones de Django y arranca el servidor local:
   ```powershell
   py -3.12 -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py runserver
   ```
   Acceso local: `http://127.0.0.1:8000/`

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
