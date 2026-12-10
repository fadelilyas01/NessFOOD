"""
Enhanced Stripe Payment Service for Ness Food.
Handles checkout sessions, webhooks, and payment processing.
"""

import stripe
import uuid
import logging
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.core.mail import EmailMessage, send_mail
from django.template.loader import render_to_string
from .utils import generate_invoice_pdf

# Initialize Stripe with API key
stripe.api_key = settings.STRIPE_SECRET_KEY

# Configure logging
logger = logging.getLogger(__name__)


class StripeService:
    """
    Service class for all Stripe operations.
    Implements PCI-DSS compliant payment processing.
    """
    
    # Default currency (Canadian Dollar)
    DEFAULT_CURRENCY = 'cad'
    
    @classmethod
    def create_checkout_session(cls, order, success_url, cancel_url):
        """
        Create a Stripe Checkout Session for an order.
        
        Args:
            order: Order instance
            success_url: URL to redirect after successful payment
            cancel_url: URL to redirect if payment is cancelled
            
        Returns:
            Stripe Checkout Session object
            
        Raises:
            stripe.error.StripeError: If Stripe API call fails
        """
        # Generate idempotency key to prevent duplicate charges
        idempotency_key = f"checkout_{order.order_number}_{uuid.uuid4().hex[:8]}"
        
        # Build line items from order
        line_items = cls._build_line_items(order)

        # Build success URL safely whether or not it already has query parameters
        separator = '&' if '?' in success_url else '?'
        formatted_success_url = f"{success_url}{separator}session_id={{CHECKOUT_SESSION_ID}}"

        # Build checkout session parameters
        session_params = {
            'payment_method_types': ['card'],
            'line_items': line_items,
            'mode': 'payment',
            'success_url': formatted_success_url,
            'cancel_url': cancel_url,
            'customer_email': order.shipping_email,
            'currency': cls.DEFAULT_CURRENCY,
            'metadata': {
                'order_id': str(order.id),
                'order_number': order.order_number,
                'user_id': str(order.user.id) if order.user else '',
            },
            'payment_intent_data': {
                'metadata': {
                    'order_id': str(order.id),
                    'order_number': order.order_number,
                },
                'description': f"Commande Ness Food #{order.order_number}",
            },
            'billing_address_collection': 'auto',
            'expires_at': int((timezone.now() + timezone.timedelta(minutes=30)).timestamp()),
            'idempotency_key': idempotency_key,
        }

        # Apply server-verified order discount if present
        if order.discount_amount and order.discount_amount > 0:
            stripe_coupon = stripe.Coupon.create(
                amount_off=cls._to_cents(order.discount_amount),
                currency=cls.DEFAULT_CURRENCY,
                duration='once',
                name=f"Remise {order.coupon.code}" if order.coupon else "Remise commande",
            )
            session_params['discounts'] = [{'coupon': stripe_coupon.id}]
        else:
            session_params['allow_promotion_codes'] = True

        # Create checkout session
        session = stripe.checkout.Session.create(**session_params)
        
        # Save session ID to order
        order.stripe_checkout_session_id = session.id
        order.save(update_fields=['stripe_checkout_session_id'])
        
        logger.info(f"Created checkout session {session.id} for order {order.order_number}")
        
        return session
    
    @classmethod
    def _build_line_items(cls, order):
        """
        Build Stripe line items from order items.
        
        Args:
            order: Order instance
            
        Returns:
            List of line item dictionaries
        """
        line_items = []
        
        for item in order.items.all():
            line_items.append({
                'price_data': {
                    'currency': cls.DEFAULT_CURRENCY,
                    'unit_amount': cls._to_cents(item.product_price),
                    'product_data': {
                        'name': item.product_name,
                        'description': f"Poids: {item.product_weight}",
                        'metadata': {
                            'product_id': str(item.product_id) if item.product else '',
                        },
                    },
                },
                'quantity': item.quantity,
            })
        
        # Add shipping as a line item if applicable
        if order.shipping_cost > 0:
            line_items.append({
                'price_data': {
                    'currency': cls.DEFAULT_CURRENCY,
                    'unit_amount': cls._to_cents(order.shipping_cost),
                    'product_data': {
                        'name': 'Frais de livraison',
                        'description': 'Livraison standard',
                    },
                },
                'quantity': 1,
            })
        
        return line_items
    
    @staticmethod
    def _to_cents(amount):
        """
        Convert decimal amount to cents for Stripe.
        
        Args:
            amount: Decimal amount in dollars
            
        Returns:
            Integer amount in cents
        """
        return int(Decimal(str(amount)) * 100)
    
    @classmethod
    def retrieve_session(cls, session_id):
        """
        Retrieve a Stripe Checkout Session by ID.
        
        Args:
            session_id: Stripe session ID
            
        Returns:
            Stripe Session object or None
        """
        try:
            return stripe.checkout.Session.retrieve(session_id)
        except stripe.error.StripeError as e:
            logger.error(f"Failed to retrieve session {session_id}: {e}")
            return None
    
    @classmethod
    def verify_webhook_signature(cls, payload, sig_header):
        """
        Verify Stripe webhook signature.
        
        Args:
            payload: Raw request body
            sig_header: Stripe signature header
            
        Returns:
            Stripe Event object
            
        Raises:
            ValueError: If payload is invalid
            stripe.error.SignatureVerificationError: If signature is invalid
        """
        if not settings.STRIPE_WEBHOOK_SECRET:
            raise ValueError("STRIPE_WEBHOOK_SECRET is not configured")

        return stripe.Webhook.construct_event(
            payload,
            sig_header,
            settings.STRIPE_WEBHOOK_SECRET
        )

    @classmethod
    def mark_order_paid(cls, order_id, payment_intent_id=None, clear_cart=True, send_email=True):
        """
        Atomically transition a PENDING order to PAID, decrement product stock,
        credit loyalty points exactly once, and optionally clear cart / send email.
        Returns (order, transitioned) where transitioned is True only on first transition.
        """
        from apps.orders.models import Order
        from apps.products.models import Product
        from apps.users.models import LoyaltyProfile

        with transaction.atomic():
            try:
                order = Order.objects.select_for_update().get(id=order_id)
            except Order.DoesNotExist:
                logger.error(f"Order {order_id} not found")
                return None, False

            if order.status != Order.Status.PENDING:
                return order, False

            order.status = Order.Status.PAID
            if payment_intent_id:
                order.stripe_payment_intent_id = payment_intent_id
            order.paid_at = timezone.now()
            order.save(update_fields=['status', 'stripe_payment_intent_id', 'paid_at', 'updated_at'])

            # Decrement product stock atomically (clamped at 0)
            for item in order.items.select_related('product').all():
                if item.product_id:
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    product.stock = max(0, product.stock - item.quantity)
                    product.save(update_fields=['stock'])

            # Credit loyalty points atomically exactly once
            if order.user_id:
                points = int(order.total)
                if points > 0:
                    LoyaltyProfile.objects.filter(user_id=order.user_id).update(
                        points=F('points') + points,
                        total_points_earned=F('total_points_earned') + points,
                    )

            # Clear user's cart
            if clear_cart and order.user and hasattr(order.user, 'cart'):
                order.user.cart.clear()

        if send_email:
            cls._send_payment_confirmation_email(order)

        logger.info(f"Order {order.order_number} marked as paid")
        return order, True
    
    @classmethod
    def handle_checkout_completed(cls, session):
        """
        Handle successful checkout session completion.
        Creates/updates order and sends confirmation email.
        
        Args:
            session: Stripe Checkout Session object
            
        Returns:
            Order instance or None
        """
        from apps.orders.models import Order
        
        order_id = session.get('metadata', {}).get('order_id')
        if not order_id:
            logger.error("No order_id in session metadata")
            return None
        
        try:
            order, transitioned = cls.mark_order_paid(
                order_id=order_id,
                payment_intent_id=session.get('payment_intent', ''),
                clear_cart=True,
                send_email=True,
            )
            if not transitioned and order is not None:
                logger.warning(f"Order {order.order_number} already processed, status: {order.status}")
            return order
        except Exception as e:
            logger.error(f"Error processing checkout completion: {e}")
            return None
    
    @classmethod
    def handle_payment_succeeded(cls, payment_intent):
        """
        Handle successful payment intent.
        
        Args:
            payment_intent: Stripe PaymentIntent object
        """
        from apps.orders.models import Order
        
        order_number = payment_intent.get('metadata', {}).get('order_number')
        if not order_number:
            return
        
        try:
            order = Order.objects.get(order_number=order_number)
            cls.mark_order_paid(
                order_id=order.id,
                payment_intent_id=payment_intent['id'],
                clear_cart=True,
                send_email=True,
            )
        except Order.DoesNotExist:
            logger.error(f"Order {order_number} not found for payment intent")
    
    @classmethod
    def handle_payment_failed(cls, payment_intent):
        """
        Handle failed payment intent.
        
        Args:
            payment_intent: Stripe PaymentIntent object
        """
        from apps.orders.models import Order
        
        order_number = payment_intent.get('metadata', {}).get('order_number')
        if not order_number:
            return
        
        try:
            with transaction.atomic():
                order = Order.objects.select_for_update().get(order_number=order_number)
                if order.status != Order.Status.PENDING:
                    return

                # Stock is only decremented upon payment confirmation; do not inflate stock on failure
                order.status = Order.Status.CANCELLED
                order.admin_notes = f"Paiement échoué - {timezone.now().strftime('%Y-%m-%d %H:%M')}"
                order.save(update_fields=['status', 'admin_notes', 'updated_at'])
            
            # Send failure notification email
            cls._send_payment_failed_email(order)
            
            logger.info(f"Order {order_number} cancelled due to payment failure")
            
        except Order.DoesNotExist:
            logger.error(f"Order {order_number} not found")
    
    @classmethod
    def handle_session_expired(cls, session):
        """
        Handle expired checkout session.
        
        Args:
            session: Stripe Checkout Session object
        """
        from apps.orders.models import Order
        
        order_id = session.get('metadata', {}).get('order_id')
        if not order_id:
            return
        
        try:
            with transaction.atomic():
                order = Order.objects.select_for_update().get(id=order_id)
                
                if order.status == Order.Status.PENDING:
                    # Stock is only decremented upon payment confirmation; do not inflate stock on expiry
                    order.status = Order.Status.CANCELLED
                    order.admin_notes = "Session de paiement expirée"
                    order.save(update_fields=['status', 'admin_notes', 'updated_at'])
                    
                    logger.info(f"Order {order.order_number} cancelled - session expired")
                
        except Order.DoesNotExist:
            pass
    
    @classmethod
    def create_refund(cls, order, amount=None, reason='requested_by_customer'):
        """
        Create a refund for an order.
        
        Args:
            order: Order instance
            amount: Amount to refund (None for full refund)
            reason: Refund reason
            
        Returns:
            Stripe Refund object or None
        """
        from apps.orders.models import Order
        
        if not order.stripe_payment_intent_id:
            logger.error(f"No payment intent for order {order.order_number}")
            return None
        
        try:
            refund_params = {
                'payment_intent': order.stripe_payment_intent_id,
                'reason': reason,
                'metadata': {
                    'order_number': order.order_number,
                },
            }
            
            if amount:
                refund_params['amount'] = cls._to_cents(amount)
            
            refund = stripe.Refund.create(**refund_params)
            
            # Update order status
            order.status = Order.Status.REFUNDED
            order.admin_notes = f"Remboursement: {refund.id}"
            order.save()
            
            logger.info(f"Refund {refund.id} created for order {order.order_number}")
            
            return refund
            
        except stripe.error.StripeError as e:
            logger.error(f"Refund failed for order {order.order_number}: {e}")
            return None
    
    @classmethod
    def _send_payment_confirmation_email(cls, order):
        """
        Send payment confirmation email to customer.
        
        Args:
            order: Order instance
        """
        try:
            subject = f"Confirmation de commande #{order.order_number} - Ness Food"
            
            message = f"""
Bonjour {order.shipping_name},

Merci pour votre commande chez Ness Food !

RÉCAPITULATIF DE VOTRE COMMANDE
================================
Numéro de commande : {order.order_number}
Date : {order.paid_at.strftime('%d/%m/%Y à %H:%M')}

ARTICLES :
"""
            for item in order.items.all():
                message += f"  - {item.product_name} x{item.quantity} : {item.subtotal:.2f} $CAD\n"
            
            message += f"""
--------------------------------
Sous-total : {order.subtotal:.2f} $CAD
Livraison : {order.shipping_cost:.2f} $CAD
TOTAL : {order.total:.2f} $CAD

LIVRAISON :
{order.shipping_name}
{order.shipping_address}
{order.shipping_postal_code} {order.shipping_city}
{order.shipping_country}

Votre commande sera préparée et expédiée dans les 24-48h.

À très bientôt sur Ness Food !
L'équipe Ness Food

---
Ceci est un email automatique, merci de ne pas y répondre.
Contact : contact@nessfood.com
"""

            # Generate PDF invoice
            pdf_invoice = generate_invoice_pdf(order)

            msg = EmailMessage(
                subject=subject,
                body=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[order.shipping_email]
            )
            msg.attach(f'Facture_NessFood_{order.order_number}.pdf', pdf_invoice, 'application/pdf')
            msg.send(fail_silently=True)
            
            logger.info(f"Confirmation email with PDF sent for order {order.order_number}")
            
        except Exception as e:
            logger.error(f"Failed to send confirmation email: {e}")
    
    @classmethod
    def _send_payment_failed_email(cls, order):
        """
        Send payment failure notification email.
        
        Args:
            order: Order instance
        """
        try:
            subject = f"Échec du paiement - Commande #{order.order_number}"
            
            message = f"""
Bonjour {order.shipping_name},

Nous n'avons malheureusement pas pu traiter votre paiement pour la commande #{order.order_number}.

Votre commande a été annulée et votre carte n'a pas été débitée.

Si vous souhaitez réessayer, vous pouvez recréer une commande sur notre site :
{settings.FRONTEND_URL}/boutique

Si vous pensez qu'il s'agit d'une erreur, n'hésitez pas à nous contacter.

L'équipe Ness Food
contact@nessfood.com
"""
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[order.shipping_email],
                fail_silently=True,
            )
            
        except Exception as e:
            logger.error(f"Failed to send payment failed email: {e}")
