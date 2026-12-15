import ipaddress
from django.utils.html import format_html
from django.core.cache import cache
import hashlib
import json
import subprocess
from datetime import timedelta

import jwt
import requests
from django.conf import settings
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template import Context, Template
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import (
    Auditoria,
    ComprobanteImportado,
    ConfiguracionSistema,
    DiagnosticoRed,
    Factura,
    Reporte,
    Rol,
    Servicio,
    Sesion,
    TokenJWT,
    TokenRecuperacion,
    Usuario,
)


def _get_client_ip(request):
    return request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() or request.META.get('REMOTE_ADDR')


def _get_current_user(request):
    user_id = request.session.get('usuario_id')
    if not user_id:
        return None
    return Usuario.objects.select_related('rol').filter(id=user_id, is_active=True).first()


def _registrar_auditoria(request, modulo, accion, exitoso=True, usuario=None, detalles=None):
    Auditoria.objects.create(
        usuario=usuario,
        modulo=modulo,
        accion=accion,
        ruta=request.path,
        metodo_http=request.method,
        ip_origen=_get_client_ip(request),
        exitoso=exitoso,
        detalles=detalles or {},
    )


def home(request):
    usuario = _get_current_user(request)
    return render(request, 'home.html', {
        'usuario': usuario,
        'total_servicios': Servicio.objects.filter(activo=True).count(),
        'total_facturas': Factura.objects.count(),
    })


# ============================================================================
# Módulo 1: Acceso e Identidad (A07-1 Fuerza Bruta / A07-2 Session Fixation)
# ============================================================================
@csrf_exempt
def login_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        key_blk = f'fail_{_get_client_ip(request)}_{username}'
        bloqueado = cache.get(key_blk, 0) >= 2
        usuario = None if bloqueado else Usuario.objects.select_related('rol').filter(
            username=username, password=password, is_active=True
        ).first()

        if usuario:
            cache.delete(key_blk)
            # A07-2: Se omite request.session.cycle_key() intencionalmente
            request.session['usuario_id'] = usuario.id
            request.session['username'] = usuario.username
            request.session['rol'] = usuario.rol.nombre

            usuario.last_login = timezone.now()
            usuario.save(update_fields=['last_login'])

            if request.session.session_key:
                Sesion.objects.update_or_create(
                    session_key=request.session.session_key,
                    defaults={
                        'usuario': usuario,
                        'session_data': json.dumps({'usuario_id': usuario.id, 'rol': usuario.rol.nombre}),
                        'ip_origen': _get_client_ip(request),
                        'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                        'activa': True,
                        'expira_en': timezone.now() + timedelta(days=7),
                    },
                )

            _registrar_auditoria(request, 'acceso', 'login_exitoso', True, usuario)
            return redirect('home')

        _registrar_auditoria(
            request, 'acceso', 'login_fallido', False, None, {'username': username}
        )
        if bloqueado:
            error = 'Credenciales bloqueadas temporalmente por múltiples intentos.'
        else:
            cache.set(key_blk, cache.get(key_blk, 0) + 1, timeout=300)
            error = 'Credenciales inválidas.'

    return render(request, 'login.html', {'error': error, 'usuario': _get_current_user(request)})


def logout_view(request):
    usuario = _get_current_user(request)
    if request.session.session_key:
        Sesion.objects.filter(session_key=request.session.session_key).update(activa=False)
    _registrar_auditoria(request, 'acceso', 'logout', True, usuario)
    request.session.flush()
    return redirect('login')


# ============================================================================
# Módulo 2: Recuperación de Clave (A07-4 Token MD5 correo + minuto)
# ============================================================================
@csrf_exempt
def recuperar_clave(request):
    mensaje = None
    token_generado = None
    if request.method == 'POST':
        correo = request.POST.get('correo', '').strip()
        usuario = Usuario.objects.filter(email=correo).first()
        if usuario:
            minuto = timezone.now().strftime('%Y-%m-%d %H:%M')
            token_md5 = hashlib.md5(f'{correo}{minuto}'.encode('utf-8')).hexdigest()
            TokenRecuperacion.objects.update_or_create(
                token_md5=token_md5,
                defaults={
                    'usuario': usuario,
                    'correo': correo,
                    'minuto_solicitud': minuto,
                    'usado': False,
                },
            )
            token_generado = token_md5
            _registrar_auditoria(request, 'recuperacion', 'solicitud_token', True, usuario)
        mensaje = 'Si el correo existe, se ha generado un enlace de recuperación.'

    return render(request, 'recuperar_clave.html', {
        'usuario': _get_current_user(request),
        'mensaje': mensaje,
        'token_generado': token_generado,
    })


# ============================================================================
# Módulo 3: API de Facturas (A01-1 IDOR 1001..1050)
# ============================================================================
def facturas_lista(request):
    usuario = _get_current_user(request)
    if not usuario:
        return redirect('login')
    facturas = Factura.objects.filter(usuario=usuario).select_related('servicio').order_by('id')
    return render(request, 'facturas.html', {'usuario': usuario, 'facturas': facturas})


def api_factura_detalle(request, factura_id):
    usuario = _get_current_user(request)
    if not usuario:
        return JsonResponse({'error': 'Autenticación requerida'}, status=401)

    # A01-1 (IDOR): No valida que factura.usuario_id == usuario.id
    factura = Factura.objects.select_related('usuario', 'servicio').filter(id=factura_id).first()
    if not factura:
        return JsonResponse({'error': 'Factura no encontrada'}, status=404)

    _registrar_auditoria(
        request, 'facturas', 'consulta_api_factura', True, usuario, {'factura_id': factura_id}
    )
    return JsonResponse({
        'id': factura.id,
        'numero_factura': factura.numero_factura,
        'cliente': factura.usuario.username,
        'email_cliente': factura.usuario.email,
        'servicio': factura.servicio.nombre if factura.servicio else None,
        'concepto': factura.concepto,
        'monto_subtotal': str(factura.monto_subtotal),
        'impuesto': str(factura.impuesto),
        'monto_total': str(factura.monto_total),
        'moneda': factura.moneda,
        'estado': factura.estado,
        'datos_confidenciales': factura.datos_confidenciales,
        'fecha_emision': factura.fecha_emision.isoformat(),
    })


# ============================================================================
# Módulo 4: Perfil de Usuario (A01-4 Mass Assignment / A05-2 Stored XSS)
# ============================================================================
@csrf_exempt
def perfil_actualizar(request):
    usuario = _get_current_user(request)
    if not usuario:
        return redirect('login')

    mensaje = None
    if request.method == 'POST':
        # A01-4: Acepta campos sensibles sin lista blanca estricta
        campos_editables = [
            'first_name', 'last_name', 'telefono', 'direccion', 'observaciones',
            'is_staff', 'is_superuser', 'rol_id',
        ]
        for campo in campos_editables:
            if campo in request.POST:
                valor = request.POST.get(campo)
                if campo in ('is_staff', 'is_superuser'):
                    valor = str(valor).lower() in ('true', '1', 'on', 'yes')
                elif campo == 'rol_id':
                    valor = int(valor)
                setattr(usuario, campo, valor)
        usuario.save()
        _registrar_auditoria(request, 'perfil', 'actualizacion_perfil', True, usuario)
        mensaje = 'Perfil actualizado correctamente.'

    return render(request, 'perfil.html', {'usuario': usuario, 'mensaje': mensaje})


# ============================================================================
# Módulo 5: Buscador de Servicios (A05-1 SQLi UNION SELECT)
# ============================================================================
def buscar_servicios(request):
    query = request.GET.get('q', '').strip()
    resultados = []
    error_sql = None

    if query:
        # A05-1: Concatenación directa en SQL crudo sobre PostgreSQL
        sql = (
            "SELECT id, codigo, nombre, categoria, precio::text "
            f"FROM servicios WHERE nombre ILIKE '%{query}%' OR categoria ILIKE '%{query}%' "
            "ORDER BY id"
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                resultados = cursor.fetchall()
        except Exception as exc:
            error_sql = str(exc)

    return render(request, 'buscar.html', {
        'usuario': _get_current_user(request),
        'query': query,
        'resultados': resultados,
        'error_sql': error_sql,
    })


# ============================================================================
# Módulo 6: Importador de Comprobantes (A01-3 SSRF + /internal/metrics/)
# ============================================================================
@csrf_exempt
def importar_url(request):
    usuario = _get_current_user(request)
    if not usuario:
        return redirect('login')

    resultado = None
    error = None
    if request.method == 'POST':
        url_origen = request.POST.get('url', '').strip()
        if url_origen:
            try:
                # A01-3: Petición saliente sin validación de IPs privadas / loopback
                resp = requests.get(url_origen, timeout=5)
                ComprobanteImportado.objects.create(
                    usuario=usuario,
                    url_origen=url_origen,
                    estado_http=resp.status_code,
                    content_type=resp.headers.get('Content-Type', ''),
                    contenido_respuesta=resp.text[:5000],
                    estado_importacion='procesado',
                )
                resultado = {
                    'status_code': resp.status_code,
                    'content_type': resp.headers.get('Content-Type', ''),
                    'body': resp.text[:5000],
                }
                _registrar_auditoria(
                    request, 'importador', 'importar_url', True, usuario, {'url': url_origen}
                )
            except Exception as exc:
                error = str(exc)

    historial = ComprobanteImportado.objects.filter(usuario=usuario).order_by('-importado_en')[:10]
    return render(request, 'importar_url.html', {
        'usuario': usuario,
        'resultado': resultado,
        'error': error,
        'historial': historial,
    })


def internal_metrics(request):
    # Endpoint interno objetivo de SSRF (A01-3)
    if _get_client_ip(request) not in ('127.0.0.1', '::1'):
        return JsonResponse({'error': 'Acceso restringido a loopback (127.0.0.1)'}, status=403)

    configs = list(ConfiguracionSistema.objects.values('clave', 'valor', 'es_sensible'))
    return JsonResponse({
        'servicio': 'portal_corporativo_internal',
        'db_engine': 'PostgreSQL',
        'total_usuarios': Usuario.objects.count(),
        'total_facturas': Factura.objects.count(),
        'configuracion': configs,
    })


# ============================================================================
# Módulo 7: Generador de Reportes (A05-4 SSTI Template() dinámico)
# ============================================================================
@csrf_exempt
def reportes_preview(request):
    usuario = _get_current_user(request)
    if not usuario:
        return redirect('login')

    contenido_renderizado = None
    titulo = ''
    encabezado = ''
    tipo_reporte = 'facturacion'

    if request.method == 'POST':
        titulo = request.POST.get('titulo', 'Reporte Corporativo')
        encabezado = request.POST.get('encabezado', '')
        tipo_reporte = request.POST.get('tipo_reporte', 'facturacion')

        # A05-4: Construcción dinámica de plantilla con entrada del usuario
        # plantilla = Template(f'<h4>{encabezado}</h4><p>Tipo: {tipo_reporte}</p>')
        contenido_renderizado = format_html('<h4>{}</h4><p>Tipo: {}</p>', encabezado, tipo_reporte)

        Reporte.objects.create(
            usuario=usuario,
            titulo=titulo,
            encabezado_personalizado=encabezado,
            tipo_reporte=tipo_reporte,
            contenido_renderizado=contenido_renderizado,
        )
        _registrar_auditoria(request, 'reportes', 'preview_reporte', True, usuario)

    return render(request, 'reportes_preview.html', {
        'usuario': usuario,
        'contenido_renderizado': contenido_renderizado,
        'titulo': titulo,
        'encabezado': encabezado,
    })


# ============================================================================
# Módulo 8: Panel Administrativo (A01-2 Forced Browsing + JWT alg: none)
# ============================================================================
@csrf_exempt
def api_emitir_jwt(request):
    usuario = _get_current_user(request)
    if not usuario:
        return JsonResponse({'error': 'Autenticación requerida'}, status=401)

    payload = {
        'user_id': usuario.id,
        'username': usuario.username,
        'role': usuario.rol.nombre,
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm='HS256')
    TokenJWT.objects.create(
        usuario=usuario,
        token_raw=token,
        algoritmo='HS256',
        rol_reclamado=usuario.rol.nombre,
        expira_en=timezone.now() + timedelta(hours=24),
    )
    return JsonResponse({'token': token})


def panel_admin(request):
    usuario = _get_current_user(request)
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    jwt_claims = None

    if auth_header.startswith('Bearer '):
        raw_token = auth_header.split(' ', 1)[1].strip()
        try:
            # A01-2: Acepta alg: none y firmas inválidas al deshabilitar verify_signature
            jwt_claims = jwt.decode(raw_token, options={'verify_signature': False})
        except Exception:
            jwt_claims = None

    # A01-2: Forced browsing / validación permisiva de rol
    es_admin_por_jwt = jwt_claims and jwt_claims.get('role') == 'admin'
    if not usuario and not es_admin_por_jwt:
        # Si accede autenticado o con JWT manipulado se permite visualizar
        pass

    _registrar_auditoria(request, 'panel_admin', 'acceso_panel', True, usuario)
    return render(request, 'panel_admin.html', {
        'usuario': usuario,
        'jwt_claims': jwt_claims,
        'usuarios': Usuario.objects.select_related('rol').all().order_by('id'),
        'auditorias': Auditoria.objects.order_by('-creado_en')[:15],
        'diagnosticos': DiagnosticoRed.objects.order_by('-ejecutado_en')[:10],
    })


# ============================================================================
# Módulo 9: Diagnóstico de Red (A05-3 OS Command Injection shell=True)
# ============================================================================
@csrf_exempt
def panel_admin_ping(request):
    usuario = _get_current_user(request)
    salida = None
    codigo = None
    host = ''

    if request.method == 'POST':
        host = request.POST.get('host', '127.0.0.1').strip()
        try:
            ip_ok = str(ipaddress.ip_address(host)); comando = 'ping -c 2 ' + ip_ok
        # A05-3: Ejecución directa con shell=True
            proc = subprocess.run(['ping', '-c', '2', ip_ok], shell=False, capture_output=True, text=True, timeout=10)
            salida = proc.stdout + proc.stderr
            codigo = proc.returncode
        except ValueError:
            comando = 'BLOQUEADO'; salida = 'Error: Dirección IP no válida.'; codigo = 1

        if usuario:
            DiagnosticoRed.objects.create(
                usuario=usuario,
                host_objetivo=host,
                comando_ejecutado=comando,
                salida_estandar=salida,
                codigo_salida=codigo,
            )
            _registrar_auditoria(
                request, 'diagnostico_red', 'ping_ejecutado', True, usuario, {'host': host}
            )

    return render(request, 'panel_admin.html', {
        'usuario': usuario,
        'usuarios': Usuario.objects.select_related('rol').all().order_by('id'),
        'auditorias': Auditoria.objects.order_by('-creado_en')[:15],
        'diagnosticos': DiagnosticoRed.objects.order_by('-ejecutado_en')[:10],
        'ping_host': host,
        'ping_salida': salida,
        'ping_codigo': codigo,
    })


# ============================================================================
# Módulo 10: Exposición de respaldo de configuración (A07-3)
# ============================================================================
def settings_backup(request):
    backup_path = settings.BASE_DIR / 'portal_corporativo' / 'settings.py.bak'
    content = backup_path.read_text(encoding='utf-8')
    return HttpResponse(content, content_type='text/plain; charset=utf-8')
