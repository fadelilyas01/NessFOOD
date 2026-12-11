
from django.db import models


class TimeStampedModel(models.Model):
    """
    An abstract base class model that provides self-updating
    'created_at' and 'updated_at' fields.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class HoneypotEvent(models.Model):
    """
    Records intrusion probes, fake admin login attempts, and automated form bots.
    Subject to mandatory 30-day retention (Loi 25 / RGPD compliance).
    """

    class Category(models.TextChoices):
        ADMIN_TRAP = 'admin_trap', 'Piège Admin (/admin/)'
        PROBE_TRAP = 'probe_trap', 'Sonde de vulnérabilité'
        FORM_BOT = 'form_bot', 'Bot formulaire'

    ip_address = models.GenericIPAddressField(db_index=True)
    path = models.CharField(max_length=255)
    method = models.CharField(max_length=10)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.PROBE_TRAP,
        db_index=True,
    )
    user_agent = models.CharField(max_length=512, blank=True)
    username_attempted = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Événement Honeypot'
        verbose_name_plural = 'Événements Honeypot'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.category}] {self.ip_address} -> {self.method} {self.path}"


class ManagerProposal(models.Model):
    """
    AI Manager Assistant proposal requiring explicit Human-in-the-Loop approval.
    The assistant NEVER executes financial, destructive, or customer-facing actions autonomously.
    """

    class ProposalType(models.TextChoices):
        STOCK_ALERT = 'stock_alert', 'Alerte Stock & Réassort'
        SECURITY_BRIEF = 'security_brief', 'Synthèse Sécurité (Honeypot)'
        CONTACT_REPLY = 'contact_reply', 'Brouillon Réponse Client'
        REVIEW_MODERATION = 'review_moderation', 'Modération Avis Client'
        DAILY_BRIEF = 'daily_brief', 'Synthèse Opérationnelle'

    class Status(models.TextChoices):
        PENDING = 'pending', 'En attente de validation'
        APPROVED = 'approved', 'Approuvée'
        REJECTED = 'rejected', 'Rejetée'

    proposal_type = models.CharField(
        max_length=30,
        choices=ProposalType.choices,
        default=ProposalType.DAILY_BRIEF,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    title = models.CharField(max_length=200)
    summary = models.TextField()
    suggested_action = models.TextField()
    context_data = models.JSONField(default=dict, blank=True)

    reviewed_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_proposals',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    manager_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Proposition Assistant IA'
        verbose_name_plural = 'Propositions Assistant IA'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_status_display()}] {self.title}"
