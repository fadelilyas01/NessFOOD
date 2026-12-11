from datetime import timedelta
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


@shared_task
def purge_expired_honeypot_events():
    """
    Enforces mandatory 30-day maximum retention on HoneypotEvent logs (Loi 25 / RGPD).
    """
    from apps.core.models import HoneypotEvent
    cutoff = timezone.now() - timedelta(days=30)
    deleted_count, _ = HoneypotEvent.objects.filter(created_at__lt=cutoff).delete()
    logger.info("Purged %d expired HoneypotEvent records", deleted_count)
    return deleted_count

@shared_task
def send_contact_email(name, email, subject, message):
    """
    Sends a contact form submission email to the administrator.
    """
    full_message = f"Nom: {name}\nEmail: {email}\n\nMessage:\n{message}"
    
    try:
        send_mail(
            subject=f"[CONTACT] {subject}",
            message=full_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.EMAIL_HOST_USER if settings.EMAIL_HOST_USER else 'admin@nessfood.com'],
            fail_silently=False,
        )
        logger.info(f"Contact email sent from {email}")
        return True
    except Exception as e:
        logger.error(f"Error sending contact email: {e}")
        return False
