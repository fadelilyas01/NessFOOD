"""
Admin configuration for Orders app.
"""

import csv
from django.contrib import admin, messages
from django.http import HttpResponse
from django.utils.html import format_html
from apps.payments.utils import generate_invoice_pdf
from .models import Order, OrderItem, OrderStatusHistory, Coupon


def _csv_safe(value):
    """Neutralize spreadsheet formula injection (=, +, -, @, tab, CR)."""
    text = str(value or '')
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return f"'{text}"
    return text


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_price', 'product_weight', 'subtotal']


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 1
    readonly_fields = ['created_at']


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_value', 'is_percentage', 'is_active', 'valid_from', 'valid_to', 'used_count', 'max_uses']
    list_filter = ['is_active', 'is_percentage']
    search_fields = ['code']
    readonly_fields = ['used_count']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'order_number', 'user', 'status_badge', 'coupon',
        'total_display', 'shipping_city', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'shipping_country', 'coupon']
    search_fields = ['order_number', 'user__email', 'shipping_name', 'shipping_email']
    readonly_fields = ['order_number', 'created_at', 'updated_at', 'paid_at']
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    actions = [
        'mark_preparing',
        'mark_shipped',
        'mark_delivered',
        'download_invoice_pdf',
        'export_orders_csv',
    ]

    def status_badge(self, obj):
        colors = {
            'pending': '#F77F00',
            'paid': '#009E60',
            'preparing': '#0D6EFD',
            'shipped': '#6F42C1',
            'delivered': '#198754',
            'cancelled': '#DC3545',
            'refunded': '#6C757D',
        }
        color = colors.get(obj.status, '#6C757D')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:600;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Statut'

    def total_display(self, obj):
        return f"{obj.total:.2f} $CAD"
    total_display.short_description = 'Total'

    @admin.action(description='Marquer comme « En préparation »')
    def mark_preparing(self, request, queryset):
        for order in queryset:
            order.status = Order.Status.PREPARING
            order.save(update_fields=['status', 'updated_at'])
            OrderStatusHistory.objects.create(order=order, status=Order.Status.PREPARING, notes='Mis à jour par admin')

    @admin.action(description='Marquer comme « Expédiée »')
    def mark_shipped(self, request, queryset):
        for order in queryset:
            order.status = Order.Status.SHIPPED
            order.save(update_fields=['status', 'updated_at'])
            OrderStatusHistory.objects.create(order=order, status=Order.Status.SHIPPED, notes='Expédiée par admin')

    @admin.action(description='Marquer comme « Livrée »')
    def mark_delivered(self, request, queryset):
        for order in queryset:
            order.status = Order.Status.DELIVERED
            order.save(update_fields=['status', 'updated_at'])
            OrderStatusHistory.objects.create(order=order, status=Order.Status.DELIVERED, notes='Livrée')

    @admin.action(description='Télécharger la facture PDF (1 commande)')
    def download_invoice_pdf(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(
                request,
                'Veuillez sélectionner exactement une commande pour générer la facture PDF.',
                level=messages.WARNING,
            )
            return None
        order = queryset.first()
        pdf_bytes = generate_invoice_pdf(order)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="Facture_NessFood_{order.order_number}.pdf"'
        return response

    @admin.action(description='Exporter la sélection en CSV comptable')
    def export_orders_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = 'attachment; filename="commandes_nessfood.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'Numéro', 'Date', 'Statut', 'Client', 'Email', 'Ville',
            'Sous-total ($CAD)', 'Code Promo', 'Remise ($CAD)', 'Livraison ($CAD)', 'Total ($CAD)'
        ])
        for order in queryset.select_related('coupon'):
            writer.writerow([
                _csv_safe(order.order_number),
                order.created_at.strftime('%Y-%m-%d %H:%M'),
                _csv_safe(order.get_status_display()),
                _csv_safe(order.shipping_name),
                _csv_safe(order.shipping_email),
                _csv_safe(order.shipping_city),
                f"{order.subtotal:.2f}",
                _csv_safe(order.coupon.code if order.coupon else ''),
                f"{order.discount_amount:.2f}",
                f"{order.shipping_cost:.2f}",
                f"{order.total:.2f}",
            ])
        return response

    fieldsets = (
        ('Informations de commande', {
            'fields': ('order_number', 'user', 'status')
        }),
        ('Livraison', {
            'fields': (
                'shipping_name', 'shipping_email', 'shipping_phone',
                'shipping_address', 'shipping_city', 'shipping_postal_code',
                'shipping_country'
            )
        }),
        ('Montants & Code Promo', {
            'fields': ('subtotal', 'coupon', 'discount_amount', 'shipping_cost', 'total')
        }),
        ('Paiement', {
            'fields': ('stripe_payment_intent_id', 'stripe_checkout_session_id', 'paid_at'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('customer_notes', 'admin_notes')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product_name', 'quantity', 'subtotal']
    list_filter = ['order__status']
    search_fields = ['product_name', 'order__order_number']
