"""
Management command to provision least-privilege Django Admin groups (Manager).
"""

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from apps.core.models import ManagerProposal
from apps.newsletter.models import Subscriber
from apps.orders.models import Coupon, Order, OrderItem, OrderStatusHistory
from apps.products.models import Category, Product, ProductImage, Review, Tag


class Command(BaseCommand):
    help = 'Creates or updates the least-privilege Manager group for back-office operations.'

    def handle(self, *args, **options):
        manager_group, created = Group.objects.get_or_create(name='Manager')

        # Least-privilege model permissions: full catalog/order operations,
        # NO Stripe refunds, NO raw webhooks, NO user account deletion.
        allowed_models = {
            Product: ['view', 'add', 'change'],
            Category: ['view', 'add', 'change'],
            Tag: ['view', 'add', 'change'],
            ProductImage: ['view', 'add', 'change', 'delete'],
            Review: ['view', 'change'],
            Order: ['view', 'change'],
            OrderItem: ['view'],
            OrderStatusHistory: ['view', 'add'],
            Coupon: ['view', 'add', 'change'],
            Subscriber: ['view'],
            ManagerProposal: ['view', 'change'],
        }

        perms = []
        for model, actions in allowed_models.items():
            ct = ContentType.objects.get_for_model(model)
            codenames = [f'{action}_{model._meta.model_name}' for action in actions]
            perms.extend(Permission.objects.filter(content_type=ct, codename__in=codenames))

        manager_group.permissions.set(perms)
        action_label = 'Créé' if created else 'Mis à jour'
        self.stdout.write(
            self.style.SUCCESS(
                f'{action_label} le groupe "Manager" avec {len(perms)} permissions (moindre privilège).'
            )
        )
