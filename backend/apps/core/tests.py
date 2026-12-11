from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.orders.models import Order
from apps.payments.utils import generate_invoice_pdf

User = get_user_model()


class SecurityHardeningTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_a = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
            first_name='Alice',
            last_name='Test',
        )
        self.user_b = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='StrongPassword123!',
            first_name='Bob',
            last_name='Test',
        )
        self.order_a = Order.objects.create(
            user=self.user_a,
            shipping_name='Alice <script>alert(1)</script> & Co',
            shipping_email='alice@example.com',
            shipping_phone='+15140000000',
            shipping_address='123 Rue <b>Test</b>',
            shipping_city='Montreal',
            shipping_postal_code='H1A1A1',
            shipping_country='Canada',
            subtotal=Decimal('40.00'),
            shipping_cost=Decimal('0.00'),
            total=Decimal('40.00'),
            stripe_checkout_session_id='cs_test_expected_session_a',
        )

    def test_payment_success_requires_authentication(self):
        response = self.client.get(f'/api/v1/payments/success/?order={self.order_a.order_number}')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_payment_success_blocks_idor(self):
        self.client.force_authenticate(user=self.user_b)
        response = self.client.get(f'/api/v1/payments/success/?order={self.order_a.order_number}')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_payment_success_blocks_mismatched_session_id(self):
        self.client.force_authenticate(user=self.user_a)
        response = self.client.get(
            f'/api/v1/payments/success/?order={self.order_a.order_number}&session_id=cs_test_forged_session'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.order_a.refresh_from_db()
        self.assertEqual(self.order_a.status, Order.Status.PENDING)

    def test_contact_rejects_crlf_header_injection(self):
        response = self.client.post('/api/v1/core/contact/', {
            'name': 'Attacker',
            'email': 'attacker@example.com',
            'subject': 'Hello\r\nBcc: victim@example.com',
            'message': 'Test message',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_change_password_revokes_existing_refresh_tokens(self):
        refresh = RefreshToken.for_user(self.user_a)
        self.client.force_authenticate(user=self.user_a)
        response = self.client.post('/api/v1/users/change-password/', {
            'old_password': 'StrongPassword123!',
            'new_password': 'NewStrongPassword456!',
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Previous refresh token must now be blacklisted
        refresh_resp = self.client.post('/api/v1/auth/refresh/', {'refresh': str(refresh)})
        self.assertEqual(refresh_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invoice_pdf_escapes_xml_markup(self):
        pdf_bytes = generate_invoice_pdf(self.order_a)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

    def test_security_headers_middleware_present(self):
        response = self.client.get('/api/v1/payments/config/')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertIn('camera=()', response['Permissions-Policy'])
        self.assertEqual(response['Cross-Origin-Opener-Policy'], 'same-origin')

    def test_svg_upload_rejected_by_image_validator(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from rest_framework.exceptions import ValidationError
        from apps.products.serializers import validate_uploaded_image

        svg_file = SimpleUploadedFile(
            'xss.svg',
            b'<svg onload="alert(1)"></svg>',
            content_type='image/svg+xml',
        )
        with self.assertRaises(ValidationError):
            validate_uploaded_image(svg_file)

    def test_admin_honeypot_logs_attempt_and_denies_login(self):
        from apps.core.models import HoneypotEvent
        from django.core.cache import cache

        cache.clear()
        response = self.client.post('/admin/', {
            'username': 'root_attacker',
            'password': 'fake_password',
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        event = HoneypotEvent.objects.filter(category=HoneypotEvent.Category.ADMIN_TRAP).first()
        self.assertIsNotNone(event)
        self.assertEqual(event.username_attempted, 'root_attacker')
        self.assertEqual(event.path, '/admin/')

    def test_probe_honeypot_logs_dotenv_and_returns_404(self):
        from apps.core.models import HoneypotEvent
        from django.core.cache import cache

        cache.clear()
        response = self.client.get('/.env')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(
            HoneypotEvent.objects.filter(
                category=HoneypotEvent.Category.PROBE_TRAP,
                path='/.env',
            ).exists()
        )

    def test_honeypot_ignores_spoofed_x_forwarded_for(self):
        from apps.core.models import HoneypotEvent
        from django.core.cache import cache

        cache.clear()
        self.client.get(
            '/wp-login.php',
            HTTP_X_FORWARDED_FOR='8.8.8.8',
            REMOTE_ADDR='127.0.0.1',
        )
        event = HoneypotEvent.objects.filter(path='/wp-login.php').first()
        self.assertIsNotNone(event)
        # Untrusted proxy -> must strictly fall back to REMOTE_ADDR
        self.assertEqual(event.ip_address, '127.0.0.1')

    def test_contact_form_honeypot_captures_bot_without_sending_email(self):
        from unittest.mock import patch
        from apps.core.models import HoneypotEvent
        from django.core.cache import cache

        cache.clear()
        with patch('apps.core.views.send_contact_email.delay') as mock_delay:
            response = self.client.post('/api/v1/core/contact/', {
                'name': 'SpamBot',
                'email': 'bot@spam.example',
                'subject': 'Promo',
                'message': 'Buy now',
                'website': 'https://spam.example',
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            mock_delay.assert_not_called()
            self.assertTrue(
                HoneypotEvent.objects.filter(category=HoneypotEvent.Category.FORM_BOT).exists()
            )

    def test_purge_honeypot_logs_enforces_30_day_retention(self):
        from datetime import timedelta
        from django.core.management import call_command
        from django.utils import timezone
        from apps.core.models import HoneypotEvent

        old_event = HoneypotEvent.objects.create(
            ip_address='198.51.100.10',
            path='/.env',
            method='GET',
            category=HoneypotEvent.Category.PROBE_TRAP,
        )
        HoneypotEvent.objects.filter(pk=old_event.pk).update(
            created_at=timezone.now() - timedelta(days=31)
        )
        recent_event = HoneypotEvent.objects.create(
            ip_address='198.51.100.11',
            path='/admin/',
            method='POST',
            category=HoneypotEvent.Category.ADMIN_TRAP,
        )

        call_command('purge_honeypot_logs')
        self.assertFalse(HoneypotEvent.objects.filter(pk=old_event.pk).exists())
        self.assertTrue(HoneypotEvent.objects.filter(pk=recent_event.pk).exists())

    def test_ai_manager_proposal_requires_admin_and_supports_hitl_decision(self):
        from django.core import mail
        from apps.core.models import ManagerProposal

        # Non-admin user must be denied (403)
        self.client.force_authenticate(user=self.user_a)
        denied = self.client.post('/api/v1/core/manager/proposals/generate/')
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        # Staff manager generates briefing and receives validation email
        admin_user = User.objects.create_user(
            username='manager_hitl',
            email='manager@nessfood.com',
            password='StrongPassword123!',
            first_name='Manager',
            last_name='HITL',
            is_staff=True,
        )
        self.client.force_authenticate(user=admin_user)
        mail.outbox.clear()

        gen_resp = self.client.post('/api/v1/core/manager/proposals/generate/')
        self.assertEqual(gen_resp.status_code, status.HTTP_201_CREATED)
        proposal_id = gen_resp.data['proposal']['id']
        self.assertEqual(gen_resp.data['proposal']['status'], ManagerProposal.Status.PENDING)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('[Validation Manager Requise]', mail.outbox[0].subject)

        # Manager explicitly approves proposal
        decide_resp = self.client.post(
            f'/api/v1/core/manager/proposals/{proposal_id}/decide/',
            {'decision': 'approved', 'manager_notes': 'Validé pour réassort.'},
        )
        self.assertEqual(decide_resp.status_code, status.HTTP_200_OK)
        proposal = ManagerProposal.objects.get(pk=proposal_id)
        self.assertEqual(proposal.status, ManagerProposal.Status.APPROVED)
        self.assertEqual(proposal.reviewed_by, admin_user)
        self.assertIsNotNone(proposal.reviewed_at)
