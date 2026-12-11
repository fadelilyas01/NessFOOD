"""
Admin interface for Core security & honeypot telemetry (read-only).
"""

from datetime import timedelta
from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from .models import HoneypotEvent, ManagerProposal


@admin.register(HoneypotEvent)
class HoneypotEventAdmin(admin.ModelAdmin):
    """
    Read-only view of captured honeypot intrusion attempts.
    Enforces 30-day retention policy via purge action.
    """
    list_display = [
        'created_at', 'category_badge', 'ip_address',
        'method', 'path', 'username_attempted'
    ]
    list_filter = ['category', 'method', 'created_at']
    search_fields = ['ip_address', 'path', 'username_attempted', 'user_agent']
    readonly_fields = [
        'ip_address', 'path', 'method', 'category',
        'user_agent', 'username_attempted', 'created_at'
    ]
    actions = ['purge_older_than_30_days']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def category_badge(self, obj):
        colors = {
            'admin_trap': '#DC3545',
            'probe_trap': '#F77F00',
            'form_bot': '#6F42C1',
        }
        color = colors.get(obj.category, '#6C757D')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:600;">{}</span>',
            color,
            obj.get_category_display(),
        )
    category_badge.short_description = 'Type'

    @admin.action(description='Purger les événements de plus de 30 jours (Loi 25 / RGPD)')
    def purge_older_than_30_days(self, request, queryset):
        cutoff = timezone.now() - timedelta(days=30)
        deleted_count, _ = HoneypotEvent.objects.filter(created_at__lt=cutoff).delete()
        self.message_user(
            request,
            f'{deleted_count} événement(s) honeypot de plus de 30 jours purgé(s).',
            level=messages.SUCCESS,
        )


@admin.register(ManagerProposal)
class ManagerProposalAdmin(admin.ModelAdmin):
    """
    Human-in-the-Loop validation interface for AI Manager proposals.
    """
    list_display = ['created_at', 'proposal_type', 'title', 'status_badge', 'reviewed_by', 'reviewed_at']
    list_filter = ['status', 'proposal_type', 'created_at']
    search_fields = ['title', 'summary', 'suggested_action']
    readonly_fields = ['created_at', 'reviewed_by', 'reviewed_at']
    actions = ['approve_proposals', 'reject_proposals']

    def status_badge(self, obj):
        colors = {
            'pending': '#F77F00',
            'approved': '#009E60',
            'rejected': '#DC3545',
        }
        color = colors.get(obj.status, '#6C757D')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:600;">{}</span>',
            color,
            obj.get_status_display(),
        )
    status_badge.short_description = 'Statut'

    @admin.action(description='Approuver les propositions sélectionnées')
    def approve_proposals(self, request, queryset):
        now = timezone.now()
        updated = queryset.filter(status=ManagerProposal.Status.PENDING).update(
            status=ManagerProposal.Status.APPROVED,
            reviewed_by=request.user,
            reviewed_at=now,
        )
        self.message_user(request, f'{updated} proposition(s) approuvée(s).', level=messages.SUCCESS)

    @admin.action(description='Rejeter les propositions sélectionnées')
    def reject_proposals(self, request, queryset):
        now = timezone.now()
        updated = queryset.filter(status=ManagerProposal.Status.PENDING).update(
            status=ManagerProposal.Status.REJECTED,
            reviewed_by=request.user,
            reviewed_at=now,
        )
        self.message_user(request, f'{updated} proposition(s) rejetée(s).', level=messages.WARNING)
