from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .tasks import send_contact_email

class ContactView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        name = request.data.get('name')
        email = request.data.get('email')
        subject = request.data.get('subject', 'Demande de contact')
        message = request.data.get('message')

        if not all([name, email, message]):
            return Response(
                {'error': 'Veuillez remplir tous les champs obligatoires (nom, email, message).'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Trigger background task
        send_contact_email.delay(name, email, subject, message)

        return Response(
            {'message': 'Votre message a été envoyé avec succès ! Nous vous répondrons dès que possible.'},
            status=status.HTTP_200_OK
        )
