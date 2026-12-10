-- ============================================================================
-- Seed inicial para db_corporativa (Laboratorio OWASP Top 10:2025 - Grupo 9)
-- ============================================================================

-- 1. Roles (4 roles)
INSERT INTO roles (nombre, descripcion, permisos) VALUES
    ('admin', 'Administrador general del portal y panel administrativo', '{"panel_admin": true, "ping": true, "reportes": true, "facturas_all": true}'::jsonb),
    ('user', 'Cliente estándar del portal de servicios y facturación', '{"panel_admin": false, "ping": false, "reportes": true, "facturas_own": true}'::jsonb),
    ('operador', 'Operador de soporte y gestión de comprobantes', '{"panel_admin": false, "ping": false, "reportes": true, "facturas_read": true}'::jsonb),
    ('auditor', 'Auditor de seguridad y revisión de bitácoras', '{"panel_admin": true, "ping": false, "reportes": true, "auditoria_read": true}'::jsonb)
ON CONFLICT (nombre) DO NOTHING;

-- 2. Usuarios (8 usuarios con contraseñas de laboratorio para pruebas A07-1)
INSERT INTO usuarios (
    username, password, email, first_name, last_name,
    telefono, direccion, observaciones, rol_id, is_active, is_staff, is_superuser
) VALUES
    (
        'admin',
        'Admin2026!',
        'admin@corp-lab.local',
        'Gabriel',
        'López',
        '+58-412-5550101',
        'Torre Empresarial, Piso 12, Caracas',
        'Cuenta administrativa principal del laboratorio.',
        (SELECT id FROM roles WHERE nombre = 'admin'),
        TRUE, TRUE, TRUE
    ),
    (
        'cliente1',
        '123456',
        'cliente1@corp-lab.local',
        'María',
        'Gómez',
        '+58-414-5550102',
        'Av. Francisco de Miranda, Chacao, Caracas',
        'Cliente corporativo con facturación mensual automática.',
        (SELECT id FROM roles WHERE nombre = 'user'),
        TRUE, FALSE, FALSE
    ),
    (
        'cliente2',
        'password',
        'cliente2@corp-lab.local',
        'Carlos',
        'Pérez',
        '+58-424-5550103',
        'Urb. Las Mercedes, Calle Principal, Caracas',
        'Solicitó revisión de comprobantes de pago Q4.',
        (SELECT id FROM roles WHERE nombre = 'user'),
        TRUE, FALSE, FALSE
    ),
    (
        'cliente3',
        'qwerty123',
        'cliente3@corp-lab.local',
        'Valeria',
        'Velasco',
        '+58-412-5550104',
        'Altamira Sur, Edif. Centro, Caracas',
        'Contacto técnico autorizado para importación de URLs.',
        (SELECT id FROM roles WHERE nombre = 'user'),
        TRUE, FALSE, FALSE
    ),
    (
        'maria.gomez',
        'maria2026',
        'maria.gomez@empresa-cliente.local',
        'María',
        'Gómez Ruiz',
        '+58-416-5550105',
        'La Castellana, Caracas',
        'Cuenta secundaria para pruebas de actualización de perfil.',
        (SELECT id FROM roles WHERE nombre = 'user'),
        TRUE, FALSE, FALSE
    ),
    (
        'carlos.perez',
        'carlos123',
        'carlos.perez@empresa-cliente.local',
        'Carlos',
        'Pérez Silva',
        '+58-414-5550106',
        'El Rosal, Av. Venezuela, Caracas',
        'Pendiente de validación fiscal RIF J-30821466-0.',
        (SELECT id FROM roles WHERE nombre = 'user'),
        TRUE, FALSE, FALSE
    ),
    (
        'operador1',
        'Operador2026!',
        'operador1@corp-lab.local',
        'Nahomi',
        'Abella',
        '+58-412-5550107',
        'Centro Corporativo UCAB, Caracas',
        'Operadora encargada de generación de reportes.',
        (SELECT id FROM roles WHERE nombre = 'operador'),
        TRUE, TRUE, FALSE
    ),
    (
        'auditor1',
        'Auditor2026!',
        'auditor1@corp-lab.local',
        'Jesús',
        'Mora',
        '+58-424-5550108',
        'Montalbán, Caracas',
        'Auditor interno de cumplimiento OWASP Top 10.',
        (SELECT id FROM roles WHERE nombre = 'auditor'),
        TRUE, TRUE, FALSE
    )
ON CONFLICT (username) DO NOTHING;

-- 3. Servicios corporativos (10 servicios para Módulo 5 Buscador /buscar/?q=)
INSERT INTO servicios (codigo, nombre, categoria, descripcion, precio, activo) VALUES
    ('SRV-001', 'Hosting Corporativo Dedicado', 'Infraestructura', 'Servidor virtual dedicado con respaldo diario y monitoreo 24/7.', 250.00, TRUE),
    ('SRV-002', 'Auditoría de Seguridad Web', 'Ciberseguridad', 'Evaluación de vulnerabilidades basada en OWASP Top 10:2025.', 850.00, TRUE),
    ('SRV-003', 'Gestión Contable Cloud', 'Finanzas', 'Plataforma de emisión y conciliación de facturas electrónicas.', 120.00, TRUE),
    ('SRV-004', 'Certificado SSL Wildcard', 'Ciberseguridad', 'Emisión y renovación automatizada de certificados TLS.', 95.00, TRUE),
    ('SRV-005', 'Respaldo Offsite PostgreSQL', 'Bases de Datos', 'Replicación continua y snapshots cifrados de PostgreSQL.', 180.00, TRUE),
    ('SRV-006', 'Monitoreo de Red y Ping', 'Redes', 'Supervisión de latencia, disponibilidad ICMP y alertas en tiempo real.', 75.00, TRUE),
    ('SRV-007', 'Consultoría DevSecOps', 'Ciberseguridad', 'Integración de análisis estático y dinámico en pipelines CI/CD.', 600.00, TRUE),
    ('SRV-008', 'Almacenamiento S3 Corporativo', 'Infraestructura', '1 TB de almacenamiento redundante para comprobantes digitales.', 60.00, TRUE),
    ('SRV-009', 'Soporte Técnico Nivel 2', 'Soporte', 'Atención prioritaria de incidencias sobre aplicaciones Django.', 150.00, TRUE),
    ('SRV-010', 'Pasarela de Pagos API', 'Finanzas', 'Conector REST para conciliación automática de transferencias.', 210.00, TRUE)
ON CONFLICT (codigo) DO NOTHING;

-- 4. Facturas: exactamente 50 registros con IDs 1001..1050 (Módulo 3; A01-1 IDOR)
INSERT INTO facturas (
    id, numero_factura, usuario_id, servicio_id, concepto,
    monto_subtotal, impuesto, monto_total, moneda, estado,
    datos_confidenciales, fecha_emision, fecha_vencimiento
)
SELECT
    gs AS id,
    'FAC-' || gs AS numero_factura,
    (
        SELECT id FROM usuarios
        WHERE username = (ARRAY['cliente1','cliente2','cliente3','maria.gomez','carlos.perez'])[((gs - 1001) % 5) + 1]
    ) AS usuario_id,
    (
        SELECT id FROM servicios
        WHERE codigo = 'SRV-' || LPAD((((gs - 1001) % 10) + 1)::TEXT, 3, '0')
    ) AS servicio_id,
    'Suscripción mensual servicio corporativo lote #' || gs AS concepto,
    ROUND((100 + ((gs - 1001) * 17.50))::NUMERIC, 2) AS monto_subtotal,
    ROUND(((100 + ((gs - 1001) * 17.50)) * 0.16)::NUMERIC, 2) AS impuesto,
    ROUND(((100 + ((gs - 1001) * 17.50)) * 1.16)::NUMERIC, 2) AS monto_total,
    'USD' AS moneda,
    (ARRAY['pagada','pendiente','vencida','pagada'])[((gs - 1001) % 4) + 1] AS estado,
    'RIF: J-' || (30000000 + gs) || '-1 | Cuenta: ****-' || RIGHT((4000 + gs)::TEXT, 4) || ' | Ref interna: TX-' || MD5(gs::TEXT) AS datos_confidenciales,
    (DATE '2026-10-01' + ((gs - 1001) % 60))::DATE AS fecha_emision,
    (DATE '2026-10-01' + ((gs - 1001) % 60) + 15)::DATE AS fecha_vencimiento
FROM generate_series(1001, 1050) AS gs
ON CONFLICT (id) DO NOTHING;

SELECT setval(
    pg_get_serial_sequence('facturas', 'id'),
    GREATEST((SELECT COALESCE(MAX(id), 1000) FROM facturas), 1050)
);

-- 5. Sesiones de ejemplo (Módulo 1; A07-2 Session Fixation)
INSERT INTO sesiones (session_key, usuario_id, session_data, ip_origen, user_agent, activa, expira_en) VALUES
    (
        'lab9fixation2026',
        (SELECT id FROM usuarios WHERE username = 'cliente1'),
        '{"_auth_user_id": "2", "role": "user"}',
        '192.168.100.10',
        'Mozilla/5.0 (X11; Linux x86_64) Kali/2026',
        TRUE,
        NOW() + INTERVAL '7 days'
    ),
    (
        'sess_admin_lab_001',
        (SELECT id FROM usuarios WHERE username = 'admin'),
        '{"_auth_user_id": "1", "role": "admin"}',
        '192.168.100.20',
        'Mozilla/5.0 (Ubuntu Server) GunicornTest',
        TRUE,
        NOW() + INTERVAL '7 days'
    )
ON CONFLICT (session_key) DO NOTHING;

-- 6. Tokens de recuperación predecibles (Módulo 2; A07-4 MD5 correo + minuto)
INSERT INTO tokens_recuperacion (usuario_id, correo, token_md5, minuto_solicitud, usado, expira_en) VALUES
    (
        (SELECT id FROM usuarios WHERE username = 'admin'),
        'admin@corp-lab.local',
        MD5('admin@corp-lab.local' || '2026-12-09 22:00'),
        '2026-12-09 22:00',
        FALSE,
        NULL
    ),
    (
        (SELECT id FROM usuarios WHERE username = 'cliente1'),
        'cliente1@corp-lab.local',
        MD5('cliente1@corp-lab.local' || '2026-12-09 22:05'),
        '2026-12-09 22:05',
        FALSE,
        NULL
    )
ON CONFLICT (token_md5) DO NOTHING;

-- 7. Comprobantes importados (Módulo 6; A01-3 SSRF /importar-url/)
INSERT INTO comprobantes_importados (usuario_id, factura_id, url_origen, estado_http, content_type, contenido_respuesta, estado_importacion)
SELECT
    (SELECT id FROM usuarios WHERE username = 'cliente1'),
    1001,
    'https://pagos.ejemplo.local/comprobantes/1001.json',
    200,
    'application/json',
    '{"comprobante": "OK-1001", "monto": 116.00}',
    'procesado'
WHERE NOT EXISTS (
    SELECT 1 FROM comprobantes_importados WHERE url_origen = 'https://pagos.ejemplo.local/comprobantes/1001.json'
);

-- 8. Reportes (Módulo 7; A05-4 SSTI Template() en /reportes/preview/)
INSERT INTO reportes (usuario_id, titulo, encabezado_personalizado, tipo_reporte, parametros, contenido_renderizado)
SELECT
    (SELECT id FROM usuarios WHERE username = 'operador1'),
    'Resumen Mensual de Facturación Q4',
    'Reporte Corporativo - Grupo 9',
    'facturacion',
    '{"mes": "noviembre", "anio": 2026}'::jsonb,
    '<h1>Reporte Corporativo - Grupo 9</h1><p>Total facturas emitidas: 50</p>'
WHERE NOT EXISTS (
    SELECT 1 FROM reportes WHERE titulo = 'Resumen Mensual de Facturación Q4'
);

-- 9. Tokens JWT (Módulo 8; A01-2 Forced Browsing + JWT alg: none en /panel-admin/)
INSERT INTO tokens_jwt (usuario_id, token_raw, algoritmo, rol_reclamado, expira_en, revocado)
SELECT
    (SELECT id FROM usuarios WHERE username = 'cliente1'),
    'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoyLCJ1c2VybmFtZSI6ImNsaWVudGUxIiwicm9sZSI6InVzZXIifQ.demo_signature',
    'HS256',
    'user',
    NOW() + INTERVAL '24 hours',
    FALSE
WHERE NOT EXISTS (
    SELECT 1 FROM tokens_jwt WHERE rol_reclamado = 'user' AND usuario_id = (SELECT id FROM usuarios WHERE username = 'cliente1')
);

-- 10. Diagnósticos de red (Módulo 9; A05-3 OS Command Injection shell=True en /panel-admin/ping/)
INSERT INTO diagnosticos_red (usuario_id, host_objetivo, comando_ejecutado, salida_estandar, codigo_salida)
SELECT
    (SELECT id FROM usuarios WHERE username = 'admin'),
    '127.0.0.1',
    'ping -c 2 127.0.0.1',
    'PING 127.0.0.1 (127.0.0.1) 56(84) bytes of data. 2 packets transmitted, 2 received, 0% packet loss.',
    0
WHERE NOT EXISTS (
    SELECT 1 FROM diagnosticos_red WHERE host_objetivo = '127.0.0.1'
);

-- 11. Configuración del sistema y métricas internas (Módulos 6 y 10; /internal/metrics/ y A07-3)
INSERT INTO configuracion_sistema (clave, valor, descripcion, es_sensible) VALUES
    ('debug_mode', 'True', 'Estado de DEBUG en Django para laboratorio (A07-3)', TRUE),
    ('app_version', '1.0.0-lab9', 'Versión del monolito Django 5.2 LTS', FALSE),
    ('internal_metrics_enabled', 'true', 'Endpoint interno /internal/metrics/ accesible vía loopback (A01-3)', FALSE),
    ('jwt_verify_signature', 'False', 'Configuración vulnerable de verificación PyJWT (A01-2)', TRUE),
    ('db_host_internal', '127.0.0.1:5432', 'Endpoint interno de PostgreSQL', TRUE)
ON CONFLICT (clave) DO NOTHING;

-- 12. Auditoría inicial
INSERT INTO auditoria (usuario_id, modulo, accion, ruta, metodo_http, ip_origen, exitoso, detalles)
SELECT
    (SELECT id FROM usuarios WHERE username = 'admin'),
    'configuracion',
    'inicializacion_bd',
    '/internal/metrics/',
    'GET',
    '127.0.0.1',
    TRUE,
    '{"mensaje": "Base de datos db_corporativa inicializada con datos de laboratorio"}'::jsonb
WHERE NOT EXISTS (
    SELECT 1 FROM auditoria WHERE accion = 'inicializacion_bd'
);
