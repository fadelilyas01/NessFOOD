"""
Defensive Honeypot subsystem for Ness Food.
- Strict trusted-proxy client IP resolution (anti-spoofing)
- Per-IP cache rate limiting to prevent database storage DoS
- Realistic decoy /admin/ login page and vulnerability scanner traps
- Zero plaintext password storage
"""

import ipaddress
import logging
from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, HttpResponseNotFound
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import HoneypotEvent

logger = logging.getLogger(__name__)

HONEYPOT_DB_WRITE_LIMIT = 20
HONEYPOT_DB_WINDOW_SECONDS = 3600


def _is_trusted_proxy(remote_addr):
    """
    Validate REMOTE_ADDR strictly against settings.TRUSTED_PROXIES using ipaddress.
    """
    trusted = getattr(settings, 'TRUSTED_PROXIES', [])
    if not trusted or not remote_addr:
        return False
    try:
        addr = ipaddress.ip_address(remote_addr)
    except ValueError:
        return False
    for entry in trusted:
        try:
            if '/' in entry:
                if addr in ipaddress.ip_network(entry, strict=False):
                    return True
            else:
                if addr == ipaddress.ip_address(entry):
                    return True
        except ValueError:
            continue
    return False


def get_client_ip(request):
    """
    Resolve client IP safely. Only honors X-Forwarded-For / CF-Connecting-IP
    when REMOTE_ADDR is an explicitly trusted proxy; otherwise strictly uses REMOTE_ADDR.
    """
    remote_addr = (request.META.get('REMOTE_ADDR') or '127.0.0.1').strip()
    if _is_trusted_proxy(remote_addr):
        cf_ip = (request.META.get('HTTP_CF_CONNECTING_IP') or '').strip()
        if cf_ip:
            try:
                return str(ipaddress.ip_address(cf_ip))
            except ValueError:
                pass
        xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
        if xff:
            candidate = xff.split(',')[0].strip()
            try:
                return str(ipaddress.ip_address(candidate))
            except ValueError:
                pass
    try:
        return str(ipaddress.ip_address(remote_addr))
    except ValueError:
        return '0.0.0.0'


def record_honeypot_event(request, category, username_attempted=''):
    """
    Record a honeypot event with per-IP rate limiting to prevent storage flooding.
    Never stores passwords.
    """
    client_ip = get_client_ip(request)
    cache_key = f'honeypot_rate:{client_ip}'
    hits = cache.get(cache_key, 0)

    if hits >= HONEYPOT_DB_WRITE_LIMIT:
        logger.warning(
            "Honeypot rate limit reached for IP=%s path=%s",
            client_ip,
            request.path[:120],
        )
        return None

    cache.set(cache_key, hits + 1, timeout=HONEYPOT_DB_WINDOW_SECONDS)

    event = HoneypotEvent.objects.create(
        ip_address=client_ip,
        path=(request.path or '')[:255],
        method=(request.method or 'GET')[:10],
        category=category,
        user_agent=(request.META.get('HTTP_USER_AGENT') or '')[:512],
        username_attempted=(username_attempted or '')[:150],
    )
    logger.warning(
        "Honeypot triggered [%s] IP=%s method=%s path=%s",
        category,
        client_ip,
        event.method,
        event.path,
    )
    return event


_DECOY_ADMIN_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="robots" content="noindex, nofollow" />
  <title>Connexion | Administration</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #f5f5f5; display: flex; align-items: center; justify-content: center; min-height: 100vh; margin: 0; }
    .box { background: #fff; padding: 32px; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.08); width: 100%; max-width: 360px; }
    h1 { font-size: 1.25rem; margin: 0 0 20px; color: #222; text-align: center; }
    label { display: block; font-size: 0.85rem; margin-bottom: 6px; color: #444; }
    input { width: 100%; box-sizing: border-box; padding: 10px 12px; margin-bottom: 16px; border: 1px solid #ccc; border-radius: 6px; }
    button { width: 100%; padding: 10px; background: #2c3e50; color: #fff; border: 0; border-radius: 6px; font-weight: 600; cursor: pointer; }
    .err { background: #fdecea; color: #b71c1c; padding: 10px 12px; border-radius: 6px; margin-bottom: 16px; font-size: 0.85rem; }
  </style>
</head>
<body>
  <div class="box">
    <h1>Administration</h1>
    __ERROR_BLOCK__
    <form method="post" action="">
      <label for="id_username">Nom d'utilisateur :</label>
      <input type="text" name="username" id="id_username" required autocomplete="username" />
      <label for="id_password">Mot de passe :</label>
      <input type="password" name="password" id="id_password" required autocomplete="current-password" />
      <button type="submit">Connexion</button>
    </form>
  </div>
</body>
</html>"""


@csrf_exempt
@require_http_methods(["GET", "POST", "HEAD"])
def fake_admin_honeypot(request, subpath=''):
    """
    Decoy /admin/ endpoint. Captures automated scanners and credential-stuffing bots
    without exposing the real Django Admin panel.
    """
    username = ''
    error_block = ''
    status_code = 200

    if request.method == 'POST':
        username = request.POST.get('username', '') or request.POST.get('email', '')
        error_block = (
            '<div class="err">Veuillez saisir un nom d\'utilisateur et un mot de passe corrects.</div>'
        )
        status_code = 401

    record_honeypot_event(
        request,
        category=HoneypotEvent.Category.ADMIN_TRAP,
        username_attempted=username,
    )

    html = _DECOY_ADMIN_HTML.replace('__ERROR_BLOCK__', error_block)
    response = HttpResponse(html, status=status_code, content_type='text/html; charset=utf-8')
    response['X-Robots-Tag'] = 'noindex, nofollow'
    response['Cache-Control'] = 'no-store'
    return response


@csrf_exempt
def probe_honeypot(request, subpath=''):
    """
    Trap common vulnerability scanner probes (/.env, /wp-login.php, /phpmyadmin/, etc.).
    """
    record_honeypot_event(
        request,
        category=HoneypotEvent.Category.PROBE_TRAP,
    )
    return HttpResponseNotFound('Not Found')
