from rest_framework import serializers, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .tasks import send_contact_email


class ContactSerializer(serializers.Serializer):
    """
    Validates contact form submissions and prevents email header injection.
    """
    name = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=254)
    subject = serializers.CharField(max_length=150, required=False, default='Demande de contact')
    message = serializers.CharField(max_length=4000)

    def _reject_crlf(self, value):
        if '\r' in value or '\n' in value:
            raise serializers.ValidationError("Caractères de retour à la ligne non autorisés.")
        return value.strip()

    def validate_name(self, value):
        return self._reject_crlf(value)

    def validate_subject(self, value):
        return self._reject_crlf(value)


class ContactView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = 'contact'

    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Trigger background task
        send_contact_email.delay(
            data['name'],
            data['email'],
            data['subject'],
            data['message'],
        )

        return Response(
            {'message': 'Votre message a été envoyé avec succès ! Nous vous répondrons dès que possible.'},
            status=status.HTTP_200_OK
        )
