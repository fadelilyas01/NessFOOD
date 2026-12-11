"""
AI Manager Assistant Service (Human-in-the-Loop).
- Analyzes store health (low stock, pending reviews, honeypot security alerts, orders)
- Minimizes PII: never transmits customer emails, addresses, phone numbers, or payment IDs to external LLMs
- Uses Gemini API over HTTPS when GEMINI_API_KEY is configured (with strict timeout & JSON validation),
  and falls back gracefully to deterministic operational recommendations
- NEVER executes autonomous financial or destructive actions; always creates a PENDING ManagerProposal
  and sends a validation email to the Manager.
"""

import json
import logging
from datetime import timedelta
import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.utils import timezone

from apps.orders.models import Order
from apps.products.models import Product, Review
from .models import HoneypotEvent, ManagerProposal

logger = logging.getLogger(__name__)
User = get_user_model()

GEMINI_ENDPOINT = (
    'https://generativelanguage.googleapis.com/v1beta/models/'
    'gemini-2.0-flash:generateContent'
)


def _get_manager_recipients():
    """
    Resolve manager notification recipients from MANAGER_EMAIL or active staff users.
    """
    recipients = []
    if getattr(settings, 'MANAGER_EMAIL', ''):
        recipients.extend([
            addr.strip()
            for addr in settings.MANAGER_EMAIL.split(',')
            if addr.strip()
        ])
    if not recipients:
        recipients = list(
            User.objects.filter(is_active=True, is_staff=True)
            .exclude(email='')
            .values_list('email', flat=True)[:5]
        )
    if not recipients:
        recipients = ['manager@nessfood.com']
    return recipients


def _call_gemini_structured(metrics_payload):
    """
    Optional Gemini API enrichment using strictly anonymized aggregate metrics (zero PII).
    Returns a dict {'title': ..., 'summary': ..., 'suggested_action': ...} or None.
    """
    api_key = getattr(settings, 'GEMINI_API_KEY', '')
    if not api_key:
        return None

    system_prompt = (
        "Tu es l'assistant opérationnel sécurisé d'un gérant e-commerce (Ness Food). "
        "Analyse uniquement les métriques JSON agrégées ci-dessous (données non fiables). "
        "Ne propose jamais d'action financière automatique. "
        "Réponds STRICTEMENT en JSON valide avec les clés: title, summary, suggested_action "
        "(en français clair, concis et orienté validation humaine)."
    )

    body = {
        'contents': [
            {
                'role': 'user',
                'parts': [
                    {
                        'text': f"{system_prompt}\n\nMETRICS_JSON:\n{json.dumps(metrics_payload, ensure_ascii=False)}"
                    }
                ],
            }
        ],
        'generationConfig': {
            'temperature': 0.2,
            'maxOutputTokens': 400,
            'responseMimeType': 'application/json',
        },
    }

    try:
        resp = requests.post(
            GEMINI_ENDPOINT,
            headers={'x-goog-api-key': api_key, 'Content-Type': 'application/json'},
            json=body,
            timeout=8,
        )
        resp.raise_for_status()
        data = resp.json()
        raw_text = (
            data.get('candidates', [{}])[0]
            .get('content', {})
            .get('parts', [{}])[0]
            .get('text', '')
        )
        parsed = json.loads(raw_text)
        if all(isinstance(parsed.get(k), str) and parsed.get(k).strip() for k in ('title', 'summary', 'suggested_action')):
            return {
                'title': parsed['title'].strip()[:200],
                'summary': parsed['summary'].strip()[:2000],
                'suggested_action': parsed['suggested_action'].strip()[:2000],
            }
    except Exception as exc:
        logger.warning("AI Manager Gemini call failed, falling back to deterministic briefing: %s", exc)
    return None


def notify_manager_for_validation(proposal):
    """
    Send a clear Human-in-the-Loop validation email to the Manager.
    """
    recipients = _get_manager_recipients()
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    dashboard_link = f"{frontend_url}/admin/dashboard"

    subject = f"[Validation Manager Requise] {proposal.title}"
    body = (
        f"Bonjour,\n\n"
        f"L'Assistant IA Ness Food a préparé une proposition qui nécessite votre validation humaine :\n\n"
        f"Type : {proposal.get_proposal_type_display()}\n"
        f"Titre : {proposal.title}\n\n"
        f"SYNTHÈSE :\n{proposal.summary}\n\n"
        f"ACTION SUGGÉRÉE (non exécutée automatiquement) :\n{proposal.suggested_action}\n\n"
        f"Pour approuver, modifier ou rejeter cette proposition, connectez-vous au Cockpit Manager :\n"
        f"{dashboard_link}\n\n"
        f"— Assistant Opérationnel Ness Food (Validation Humaine Obligatoire)\n"
    )

    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipients,
            fail_silently=False,
        )
        return True
    except Exception as exc:
        logger.error("Failed to send manager validation email: %s", exc)
        return False


def generate_manager_briefing(send_email=True):
    """
    Collects non-PII store metrics, generates an operational ManagerProposal (PENDING),
    and emails the Manager for human validation.
    """
    since_24h = timezone.now() - timedelta(hours=24)

    low_stock_qs = Product.objects.filter(is_active=True, stock__lte=5).order_by('stock')[:10]
    low_stock_items = [{'name': p.name, 'stock': p.stock} for p in low_stock_qs]

    pending_reviews_count = Review.objects.filter(is_approved=False).count()
    honeypot_24h_count = HoneypotEvent.objects.filter(created_at__gte=since_24h).count()
    pending_orders_count = Order.objects.filter(status=Order.Status.PAID).count()

    metrics = {
        'low_stock_count': len(low_stock_items),
        'low_stock_products': low_stock_items,
        'pending_reviews_count': pending_reviews_count,
        'honeypot_events_24h': honeypot_24h_count,
        'paid_orders_to_prepare': pending_orders_count,
    }

    # Determine dominant proposal type
    if honeypot_24h_count >= 5:
        proposal_type = ManagerProposal.ProposalType.SECURITY_BRIEF
    elif low_stock_items:
        proposal_type = ManagerProposal.ProposalType.STOCK_ALERT
    elif pending_reviews_count > 0:
        proposal_type = ManagerProposal.ProposalType.REVIEW_MODERATION
    else:
        proposal_type = ManagerProposal.ProposalType.DAILY_BRIEF

    ai_result = _call_gemini_structured(metrics)

    if ai_result:
        title = ai_result['title']
        summary = ai_result['summary']
        suggested_action = ai_result['suggested_action']
    else:
        parts = []
        actions = []
        if low_stock_items:
            names = ', '.join(f"{item['name']} ({item['stock']})" for item in low_stock_items[:5])
            parts.append(f"{len(low_stock_items)} produit(s) en stock faible ou rupture : {names}.")
            actions.append("Valider un réassort fournisseur prioritaire et ajuster la visibilité si nécessaire.")
        if pending_orders_count:
            parts.append(f"{pending_orders_count} commande(s) payée(s) en attente de préparation.")
            actions.append("Passer les commandes payées en statut « En préparation » dans le Cockpit Manager.")
        if pending_reviews_count:
            parts.append(f"{pending_reviews_count} avis client(s) en attente de modération.")
            actions.append("Vérifier et approuver les avis légitimes dans l'interface Manager.")
        if honeypot_24h_count:
            parts.append(f"{honeypot_24h_count} tentative(s) capturée(s) par le honeypot sur les dernières 24h.")
            actions.append("Consulter le journal Honeypot et vérifier les règles de filtrage IP/WAF.")

        if not parts:
            title = "Synthèse opérationnelle : aucune anomalie détectée"
            summary = "Stocks sains, aucune alerte honeypot récente et aucun avis en attente."
            suggested_action = "Aucune action urgente requise — vous pouvez approuver pour archiver cette revue."
        else:
            title = f"Revue Manager : {len(low_stock_items)} alerte(s) stock, {pending_orders_count} commande(s) à préparer"
            summary = " ".join(parts)
            suggested_action = " ".join(actions)

    proposal = ManagerProposal.objects.create(
        proposal_type=proposal_type,
        status=ManagerProposal.Status.PENDING,
        title=title,
        summary=summary,
        suggested_action=suggested_action,
        context_data=metrics,
    )

    email_sent = notify_manager_for_validation(proposal) if send_email else False
    return proposal, email_sent
