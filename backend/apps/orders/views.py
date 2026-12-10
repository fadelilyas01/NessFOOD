"""
Views for Orders app.
"""

from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Order, OrderItem
from .serializers import (
    OrderListSerializer,
    OrderDetailSerializer,
    CreateOrderSerializer,
    UpdateOrderStatusSerializer,
)
from apps.cart.models import Cart
from .models import Coupon
from django.db import transaction
from django.utils import timezone
from django.db.models import Sum, Count, F
from django.db.models.functions import TruncDate
from datetime import timedelta


class OrderListView(generics.ListAPIView):
    """
    List user's orders.
    """
    serializer_class = OrderListSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)


class OrderDetailView(generics.RetrieveAPIView):
    """
    Retrieve order details.
    """
    serializer_class = OrderDetailSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'order_number'
    
    def get_queryset(self):
        # Regular users can only see their own orders
        user = self.request.user
        if user.is_admin or user.is_staff:
            return Order.objects.all()
        return Order.objects.filter(user=user)


class CreateOrderView(APIView):
    """
    Create a new order from the user's cart.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Get user's cart
        try:
            cart = Cart.objects.get(user=request.user)
        except Cart.DoesNotExist:
            return Response({
                'error': 'Votre panier est vide.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not cart.items.exists():
            return Response({
                'error': 'Votre panier est vide.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        
        # Create order atomically with row-level locks on coupon and stock checks
        with transaction.atomic():
            cart_items = list(cart.items.select_related('product').all())
            for cart_item in cart_items:
                if not cart_item.product.is_active or cart_item.quantity > cart_item.product.stock:
                    return Response({
                        'error': f'Stock insuffisant pour {cart_item.product.name}.'
                    }, status=status.HTTP_400_BAD_REQUEST)

            coupon = None
            discount_amount = 0
            coupon_code = serializer.validated_data.pop('coupon_code', None)

            if coupon_code:
                try:
                    locked_coupon = Coupon.objects.select_for_update().get(code__iexact=coupon_code)
                    if locked_coupon.is_valid:
                        coupon = locked_coupon
                        if coupon.is_percentage:
                            discount_amount = (cart.total * coupon.discount_value) / 100
                        else:
                            discount_amount = coupon.discount_value
                        discount_amount = min(discount_amount, cart.total)

                        Coupon.objects.filter(pk=coupon.pk).update(used_count=F('used_count') + 1)
                except Coupon.DoesNotExist:
                    pass

            final_total = max(0, cart.total - discount_amount) + cart.shipping_cost

            order = Order.objects.create(
                user=request.user,
                subtotal=cart.total,
                shipping_cost=cart.shipping_cost,
                discount_amount=discount_amount,
                total=final_total,
                coupon=coupon,
                **serializer.validated_data
            )

            for cart_item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    product_name=cart_item.product.name,
                    product_price=cart_item.product.price,
                    product_weight=cart_item.product.weight,
                    quantity=cart_item.quantity
                )
        
        return Response({
            'message': 'Commande créée avec succès.',
            'order': OrderDetailSerializer(order).data
        }, status=status.HTTP_201_CREATED)


class AdminOrderListView(generics.ListAPIView):
    """
    List all orders (admin only).
    """
    serializer_class = OrderListSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = Order.objects.all()
    filterset_fields = ['status']


class AdminUpdateOrderView(APIView):
    """
    Update order status (admin only).
    """
    permission_classes = [permissions.IsAdminUser]
    
    def patch(self, request, order_number):
        try:
            order = Order.objects.get(order_number=order_number)
        except Order.DoesNotExist:
            return Response({
                'error': 'Commande non trouvée.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        serializer = UpdateOrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        order.status = serializer.validated_data['status']
        if 'admin_notes' in serializer.validated_data:
            order.admin_notes = serializer.validated_data['admin_notes']
        order.save()
        
        return Response({
            'message': 'Statut de la commande mis à jour.',
            'order': OrderDetailSerializer(order).data
        })

class ValidateCouponView(APIView):
    """
    Validate a coupon code and return its discount info.
    """
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'coupon'

    def post(self, request):
        code = request.data.get('code', None)
        if not code:
            return Response({'error': 'Code promo manquant.'}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            coupon = Coupon.objects.get(code__iexact=code)
        except Coupon.DoesNotExist:
            return Response({'error': 'Code promo invalide.'}, status=status.HTTP_404_NOT_FOUND)
            
        if not coupon.is_valid:
            return Response({'error': 'Ce code promo a expiré ou nest plus valide.'}, status=status.HTTP_400_BAD_REQUEST)
            
        return Response({
            'message': 'Code promo valide.',
            'coupon': {
                'code': coupon.code,
                'is_percentage': coupon.is_percentage,
                'discount_value': float(coupon.discount_value)
            }
        })

class AnalyticsView(APIView):
    """
    Get order statistics for the admin dashboard.
    """
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        today = timezone.now().date()
        seven_days_ago = today - timedelta(days=7)
        thirty_days_ago = today - timedelta(days=30)

        # 1. Overall Stats (30 days)
        stats_30d = Order.objects.filter(
            created_at__date__gte=thirty_days_ago,
            status=Order.Status.PAID
        ).aggregate(
            total_revenue=Sum('total'),
            order_count=Count('id')
        )

        # 2. Revenue by day (last 7 days)
        daily_revenue = Order.objects.filter(
            created_at__date__gte=seven_days_ago,
            status=Order.Status.PAID
        ).annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(
            revenue=Sum('total')
        ).order_by('date')

        # 3. Top Products (Top 5)
        top_products = OrderItem.objects.filter(
            order__status=Order.Status.PAID
        ).values(
            'product__name'
        ).annotate(
            total_quantity=Sum('quantity'),
            total_sales=Sum(F('quantity') * F('product_price'))
        ).order_by('-total_quantity')[:5]

        return Response({
            'summary': {
                'revenue_30d': float(stats_30d['total_revenue'] or 0),
                'orders_30d': stats_30d['order_count'] or 0,
            },
            'daily_revenue': [
                {'date': item['date'].strftime('%Y-%m-%d'), 'revenue': float(item['revenue'] or 0)}
                for item in daily_revenue
            ],
            'top_products': [
                {
                    'name': item['product__name'],
                    'quantity': item['total_quantity'],
                    'sales': float(item['total_sales'] or 0)
                }
                for item in top_products
            ]
        })
