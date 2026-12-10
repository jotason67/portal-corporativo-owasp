from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    # Módulo 1: Acceso e Identidad (A07-1, A07-2)
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Módulo 2: Recuperación de Clave (A07-4)
    path('recuperar-clave/', views.recuperar_clave, name='recuperar_clave'),

    # Módulo 3: Facturas y API IDOR (A01-1)
    path('facturas/', views.facturas_lista, name='facturas_lista'),
    path('api/v1/facturas/<int:factura_id>/', views.api_factura_detalle, name='api_factura_detalle'),

    # Módulo 4: Perfil de Usuario (A01-4, A05-2)
    path('perfil/actualizar/', views.perfil_actualizar, name='perfil_actualizar'),

    # Módulo 5: Buscador de Servicios (A05-1)
    path('buscar/', views.buscar_servicios, name='buscar_servicios'),

    # Módulo 6: Importador de Comprobantes SSRF (A01-3)
    path('importar-url/', views.importar_url, name='importar_url'),
    path('internal/metrics/', views.internal_metrics, name='internal_metrics'),

    # Módulo 7: Generador de Reportes SSTI (A05-4)
    path('reportes/preview/', views.reportes_preview, name='reportes_preview'),

    # Módulo 8: Panel Administrativo + JWT (A01-2)
    path('panel-admin/', views.panel_admin, name='panel_admin'),
    path('api/v1/auth/token/', views.api_emitir_jwt, name='api_emitir_jwt'),

    # Módulo 9: Diagnóstico de Red OS Command Injection (A05-3)
    path('panel-admin/ping/', views.panel_admin_ping, name='panel_admin_ping'),

    # Módulo 10: Exposición de configuración (A07-3)
    path('settings.py.bak', views.settings_backup, name='settings_backup'),
]
