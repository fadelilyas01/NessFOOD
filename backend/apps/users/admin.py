"""
Admin configuration for Users app.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, ShippingAddress, LoyaltyProfile


class LoyaltyProfileInline(admin.StackedInline):
    model = LoyaltyProfile
    can_delete = False
    extra = 0
    fields = ['points', 'total_points_earned', 'updated_at']
    readonly_fields = ['updated_at']


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom User admin with inline Loyalty Profile.
    """
    list_display = ['email', 'username', 'full_name', 'role', 'loyalty_points', 'is_active', 'created_at']
    list_filter = ['role', 'is_active', 'is_staff', 'created_at']
    search_fields = ['email', 'username', 'first_name', 'last_name']
    ordering = ['-created_at']
    inlines = [LoyaltyProfileInline]

    def loyalty_points(self, obj):
        if hasattr(obj, 'loyalty_profile'):
            return f"{obj.loyalty_profile.points} pts"
        return "0 pts"
    loyalty_points.short_description = 'Fidélité'

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('role', 'phone')
        }),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('email', 'first_name', 'last_name', 'role', 'phone')
        }),
    )


@admin.register(LoyaltyProfile)
class LoyaltyProfileAdmin(admin.ModelAdmin):
    """
    Loyalty profile admin for managing customer points.
    """
    list_display = ['user', 'points', 'total_points_earned', 'updated_at']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    ordering = ['-points']
    readonly_fields = ['updated_at']


@admin.register(ShippingAddress)
class ShippingAddressAdmin(admin.ModelAdmin):
    """
    Shipping Address admin.
    """
    list_display = ['full_name', 'user', 'city', 'postal_code', 'is_default']
    list_filter = ['country', 'is_default']
    search_fields = ['full_name', 'city', 'user__email']
