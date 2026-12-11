"""
URL configuration for Ness Food E-commerce Backend.
"""

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from apps.core.honeypot import fake_admin_honeypot, probe_honeypot

urlpatterns = [
    # Real Admin panel (moved off /admin/ via ADMIN_URL_PATH)
    path(settings.ADMIN_URL_PATH, admin.site.urls),

    # Honeypot decoy admin & vulnerability scanner traps
    path('admin/', fake_admin_honeypot, name='admin_honeypot_root'),
    path('admin/<path:subpath>', fake_admin_honeypot, name='admin_honeypot_sub'),
    path('wp-admin/', fake_admin_honeypot, name='wp_admin_honeypot'),
    path('wp-admin/<path:subpath>', fake_admin_honeypot, name='wp_admin_honeypot_sub'),
    path('wp-login.php', probe_honeypot, name='wp_login_honeypot'),
    path('phpmyadmin/', probe_honeypot, name='pma_honeypot'),
    path('phpmyadmin/<path:subpath>', probe_honeypot, name='pma_honeypot_sub'),
    path('.env', probe_honeypot, name='dotenv_honeypot'),
    path('.git/config', probe_honeypot, name='git_config_honeypot'),
    path('xmlrpc.php', probe_honeypot, name='xmlrpc_honeypot'),
    path('config.php', probe_honeypot, name='config_php_honeypot'),
    path('backup.sql', probe_honeypot, name='backup_sql_honeypot'),

    # API v1
    path('api/v1/auth/', include('apps.users.urls')),
    path('api/v1/users/', include('apps.users.urls_profile')),
    path('api/v1/products/', include('apps.products.urls')),
    path('api/v1/cart/', include('apps.cart.urls')),
    path('api/v1/orders/', include('apps.orders.urls')),
    path('api/v1/payments/', include('apps.payments.urls')),
    path('api/v1/newsletter/', include('apps.newsletter.urls')),
    path('api/v1/core/', include('apps.core.urls')),
]

# Expose API documentation and media files only in development
if settings.DEBUG:
    urlpatterns += [
        path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
        path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
