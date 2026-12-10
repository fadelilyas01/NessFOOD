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
