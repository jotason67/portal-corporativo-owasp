"""
Modelos ORM mapeados a las tablas de PostgreSQL en db_corporativa (database/01_schema.sql).
Se utiliza managed = False para respetar el DDL exacto de PostgreSQL 16/19.
"""
from django.db import models


class Rol(models.Model):
    nombre = models.TextField(unique=True)
    descripcion = models.TextField(default='')
    permisos = models.JSONField(default=dict)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'roles'

    def __str__(self):
        return self.nombre


class Usuario(models.Model):
    username = models.TextField(unique=True)
    password = models.TextField()
    email = models.TextField(unique=True)
    first_name = models.TextField(default='')
    last_name = models.TextField(default='')
    telefono = models.TextField(default='')
    direccion = models.TextField(default='')
    observaciones = models.TextField(default='')
    rol = models.ForeignKey(Rol, on_delete=models.RESTRICT, db_column='rol_id')
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    last_login = models.DateTimeField(null=True, blank=True)
    date_joined = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = 'usuarios'

    def __str__(self):
        return self.username


class Sesion(models.Model):
    session_key = models.TextField(primary_key=True)
    usuario = models.ForeignKey(
        Usuario, null=True, blank=True, on_delete=models.CASCADE, db_column='usuario_id'
    )
    session_data = models.TextField(default='')
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(default='')
    activa = models.BooleanField(default=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    expira_en = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'sesiones'


class TokenRecuperacion(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='usuario_id')
    correo = models.TextField()
    token_md5 = models.TextField(unique=True)
    minuto_solicitud = models.TextField()
    usado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    expira_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'tokens_recuperacion'


class Servicio(models.Model):
    codigo = models.TextField(unique=True)
    nombre = models.TextField()
    categoria = models.TextField()
    descripcion = models.TextField(default='')
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'servicios'

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'


class Factura(models.Model):
    numero_factura = models.TextField(unique=True)
    usuario = models.ForeignKey(Usuario, on_delete=models.RESTRICT, db_column='usuario_id')
    servicio = models.ForeignKey(
        Servicio, null=True, blank=True, on_delete=models.SET_NULL, db_column='servicio_id'
    )
    concepto = models.TextField()
    monto_subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    impuesto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_total = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.TextField(default='USD')
    estado = models.TextField(default='pendiente')
    datos_confidenciales = models.TextField(default='')
    fecha_emision = models.DateField()
    fecha_vencimiento = models.DateField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'facturas'

    def __str__(self):
        return self.numero_factura


class ComprobanteImportado(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='usuario_id')
    factura = models.ForeignKey(
        Factura, null=True, blank=True, on_delete=models.SET_NULL, db_column='factura_id'
    )
    url_origen = models.TextField()
    estado_http = models.IntegerField(null=True, blank=True)
    content_type = models.TextField(null=True, blank=True)
    contenido_respuesta = models.TextField(null=True, blank=True)
    estado_importacion = models.TextField(default='procesado')
    importado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'comprobantes_importados'


class Reporte(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='usuario_id')
    titulo = models.TextField()
    encabezado_personalizado = models.TextField(default='')
    tipo_reporte = models.TextField()
    parametros = models.JSONField(default=dict)
    contenido_renderizado = models.TextField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'reportes'


class TokenJWT(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='usuario_id')
    token_raw = models.TextField()
    algoritmo = models.TextField(default='HS256')
    rol_reclamado = models.TextField()
    emitido_en = models.DateTimeField(auto_now_add=True)
    expira_en = models.DateTimeField(null=True, blank=True)
    revocado = models.BooleanField(default=False)

    class Meta:
        managed = False
        db_table = 'tokens_jwt'


class DiagnosticoRed(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='usuario_id')
    host_objetivo = models.TextField()
    comando_ejecutado = models.TextField()
    salida_estandar = models.TextField(null=True, blank=True)
    codigo_salida = models.IntegerField(null=True, blank=True)
    ejecutado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'diagnosticos_red'


class ConfiguracionSistema(models.Model):
    clave = models.TextField(primary_key=True)
    valor = models.TextField()
    descripcion = models.TextField(default='')
    es_sensible = models.BooleanField(default=False)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = 'configuracion_sistema'


class Auditoria(models.Model):
    usuario = models.ForeignKey(
        Usuario, null=True, blank=True, on_delete=models.SET_NULL, db_column='usuario_id'
    )
    modulo = models.TextField()
    accion = models.TextField()
    ruta = models.TextField(null=True, blank=True)
    metodo_http = models.TextField(null=True, blank=True)
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    exitoso = models.BooleanField(default=True)
    detalles = models.JSONField(default=dict)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'auditoria'
