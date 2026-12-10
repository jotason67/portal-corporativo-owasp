# Base de Datos `db_corporativa`

Base de datos PostgreSQL diseñada para el portal web de gestión de servicios y facturación del **Grupo 9 (Ciberseguridad - UCAB)**, cubriendo los 10 módulos web, los 12 vectores de ataque OWASP Top 10:2025 y las 5 tablas principales especificadas en el anteproyecto (`roles`, `usuarios`, `sesiones`, `facturas`, `auditoria`).

## Datos de Conexión (Entorno Local / Laboratorio)

- **Host:** `127.0.0.1`
- **Puerto:** `5432`
- **Base de datos:** `db_corporativa`
- **Usuario de aplicación:** `corp_app`
- **Contraseña:** `CorpLab2026!`
- **Codificación:** `UTF8`

## Archivos

- `01_schema.sql`: DDL completo (12 tablas, llaves foráneas, restricciones `CHECK`, índices sobre todas las FKs y de búsqueda, triggers `actualizado_en` y permisos para `corp_app`).
- `02_seed.sql`: Datos semilla de prueba (4 roles, 8 usuarios, 10 servicios, 50 facturas con IDs `1001..1050` y registros iniciales para los demás módulos).

## Mapeo Módulos / Ataques -> Tablas y Columnas Clave

| Módulo | Ruta / Vista | Ataque(s) | Tablas y Columnas Clave |
| --- | --- | --- | --- |
| 1. Acceso e Identidad | `POST /login/` | A07-1 (Fuerza Bruta) y A07-2 (Session Fixation) | `usuarios` (`username`, `password`, `last_login`), `roles`, `sesiones` (`session_key`, `usuario_id`, `activa`, `expira_en`), `auditoria` (`exitoso`, `ip_origen`) |
| 2. Recuperación de Clave | `POST /recuperar-clave/` | A07-4 (Token MD5 correo + minuto) | `tokens_recuperacion` (`usuario_id`, `correo`, `token_md5`, `minuto_solicitud`, `usado`, `expira_en`) |
| 3. API de Facturas (Cliente) | `GET /api/v1/facturas/<id>/` | A01-1 (IDOR `1001..1050`) | `facturas` (`id` desde `1001` hasta `1050`, `usuario_id`, `datos_confidenciales`, `monto_total`, `estado`) |
| 4. Perfil de Usuario | `POST /perfil/actualizar/` | A01-4 (Mass Assignment) y A05-2 (Stored XSS `\|safe`) | `usuarios` (`is_staff`, `is_superuser`, `rol_id`, `observaciones`, `telefono`, `direccion`) |
| 5. Buscador de Servicios/Clientes | `GET /buscar/?q=` | A05-1 (SQLi `UNION SELECT`) | `servicios` (`codigo`, `nombre`, `categoria`, `descripcion`, `precio`) y `usuarios` |
| 6. Importador de Comprobantes | `POST /importar-url/` + `/internal/metrics/` | A01-3 (SSRF hacia `127.0.0.1`) | `comprobantes_importados` (`url_origen`, `estado_http`, `contenido_respuesta`), `configuracion_sistema` |
| 7. Generador de Reportes | `POST /reportes/preview/` | A05-4 (SSTI `Template()`) | `reportes` (`titulo`, `encabezado_personalizado`, `tipo_reporte`, `contenido_renderizado`) |
| 8. Panel Administrativo | `GET /panel-admin/` | A01-2 (Forced Browsing + JWT `alg: none`) | `tokens_jwt` (`token_raw`, `algoritmo`, `rol_reclamado`, `revocado`), `roles`, `usuarios` |
| 9. Diagnóstico de Red (Admin) | `POST /panel-admin/ping/` | A05-3 (OS Command Injection `shell=True`) | `diagnosticos_red` (`host_objetivo`, `comando_ejecutado`, `salida_estandar`, `codigo_salida`) |
| 10. Configuración / Servidor | `GET /settings.py.bak` + `DEBUG = True` | A07-3 (Exposición `SECRET_KEY` y clave PostgreSQL) | `configuracion_sistema` (`clave`, `valor`, `es_sensible`), `auditoria` |

## Importación Manual en la VM Ubuntu Server (PostgreSQL 16)

```bash
sudo -u postgres psql -c "CREATE ROLE corp_app LOGIN PASSWORD 'CorpLab2026!';"
sudo -u postgres psql -c "CREATE DATABASE db_corporativa OWNER corp_app ENCODING 'UTF8';"
sudo -u postgres psql -d db_corporativa -f 01_schema.sql
sudo -u postgres psql -d db_corporativa -f 02_seed.sql
```
