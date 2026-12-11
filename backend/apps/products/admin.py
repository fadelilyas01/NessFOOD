"""
Admin configuration for Products app.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, ProductImage, Tag, Review


class ProductImageInline(admin.TabularInline):
    """
    Inline for product images with thumbnail preview.
    """
    model = ProductImage
    extra = 1
    readonly_fields = ['preview']

    def preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="height: 48px; width: 64px; object-fit: cover; border-radius: 6px;" />',
                obj.image.url
            )
        return '-'
    preview.short_description = 'Aperçu'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """
    Category admin.
    """
    list_display = ['name', 'slug', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'color_badge']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}

    def color_badge(self, obj):
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:999px;background:{};color:#fff;font-size:11px;font-weight:600;">{}</span>',
            obj.color or '#009E60',
            obj.color or '-'
        )
    color_badge.short_description = 'Couleur'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """
    Product admin synchronized with storefront visibility & stock badges.
    """
    list_display = [
        'thumbnail', 'name', 'price_display', 'stock_badge',
        'category', 'is_active', 'is_featured', 'is_hero_slider'
    ]
    list_display_links = ['thumbnail', 'name']
    list_editable = ['is_active', 'is_featured', 'is_hero_slider']
    list_filter = ['category', 'is_active', 'is_featured', 'is_hero_slider', 'tags', 'created_at']
    search_fields = ['name', 'description', 'short_description']
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ['tags', 'related_products']
    inlines = [ProductImageInline]

    def thumbnail(self, obj):
        img = obj.images.filter(is_primary=True).first() or obj.images.first()
        if img and img.image:
            return format_html(
                '<img src="{}" style="height: 40px; width: 52px; object-fit: cover; border-radius: 6px;" />',
                img.image.url
            )
        return '-'
    thumbnail.short_description = 'Image'

    def price_display(self, obj):
        return f"{obj.price:.2f} $CAD"
    price_display.short_description = 'Prix'

    def stock_badge(self, obj):
        if obj.stock == 0:
            color, label = '#DC3545', 'Rupture (0)'
        elif obj.stock <= 5:
            color, label = '#F77F00', f'Faible ({obj.stock})'
        else:
            color, label = '#009E60', f'En stock ({obj.stock})'
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:600;">{}</span>',
            color,
            label
        )
    stock_badge.short_description = 'Stock'

    fieldsets = (
        ('Informations principales', {
            'fields': ('name', 'slug', 'short_description', 'description', 'category')
        }),
        ('Prix et stock', {
            'fields': ('price', 'original_price', 'weight', 'stock')
        }),
        ('Tags et suggestions', {
            'fields': ('tags', 'related_products')
        }),
        ('Contenu additionnel', {
            'fields': ('instructions', 'nutrition_info')
        }),
        ('Statut et visibilité (Boutique & Slider)', {
            'fields': ('is_active', 'is_featured', 'is_hero_slider')
        }),
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """
    Customer product reviews moderation.
    """
    list_display = ['product', 'user', 'rating', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'rating', 'created_at']
    list_editable = ['is_approved']
    search_fields = ['product__name', 'user__email', 'comment']
    actions = ['approve_reviews']

    @admin.action(description='Approuver les avis sélectionnés')
    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    """
    Product Image admin.
    """
    list_display = ['product', 'is_primary', 'order']
    list_filter = ['is_primary', 'product']
