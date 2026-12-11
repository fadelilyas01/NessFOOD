from django.utils import timezone
from rest_framework import permissions, serializers, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .ai_manager import generate_manager_briefing
from .honeypot import record_honeypot_event
from .models import HoneypotEvent, ManagerProposal
from .tasks import send_contact_email


class ContactSerializer(serializers.Serializer):
    """
    Validates contact form submissions, includes an invisible bot honeypot field,
    and prevents email header injection.
    """
    name = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=254)
    subject = serializers.CharField(max_length=150, required=False, default='Demande de contact')
    message = serializers.CharField(max_length=4000)
    website = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')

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

        # Honeypot trap: if an automated bot fills the hidden 'website' field, log and drop silently
        if data.get('website'):
            record_honeypot_event(
                request,
                category=HoneypotEvent.Category.FORM_BOT,
                username_attempted=data.get('email', ''),
            )
            return Response(
                {'message': 'Votre message a été envoyé avec succès ! Nous vous répondrons dès que possible.'},
                status=status.HTTP_200_OK
            )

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


class ManagerProposalSerializer(serializers.ModelSerializer):
    proposal_type_display = serializers.CharField(source='get_proposal_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    reviewed_by_email = serializers.CharField(source='reviewed_by.email', read_only=True, default=None)

    class Meta:
        model = ManagerProposal
        fields = [
            'id', 'proposal_type', 'proposal_type_display', 'status', 'status_display',
            'title', 'summary', 'suggested_action', 'context_data',
            'reviewed_by_email', 'reviewed_at', 'manager_notes', 'created_at',
        ]


class ManagerDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=['approved', 'rejected'])
    manager_notes = serializers.CharField(max_length=1000, required=False, allow_blank=True, default='')


class ManagerProposalListView(APIView):
    """
    List AI Manager proposals for human review (Admin/Manager only).
    """
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        status_filter = request.query_params.get('status')
        qs = ManagerProposal.objects.select_related('reviewed_by').all()
        if status_filter in {c[0] for c in ManagerProposal.Status.choices}:
            qs = qs.filter(status=status_filter)
        serializer = ManagerProposalSerializer(qs[:30], many=True)
        return Response(serializer.data)


class GenerateManagerProposalView(APIView):
    """
    Triggers an AI Manager analysis and emails the Manager for human validation.
    """
    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        proposal, email_sent = generate_manager_briefing(send_email=True)
        return Response(
            {
                'message': (
                    'Proposition générée et courriel de validation envoyé au manager.'
                    if email_sent
                    else 'Proposition générée (en attente de validation humaine).'
                ),
                'email_sent': email_sent,
                'proposal': ManagerProposalSerializer(proposal).data,
            },
            status=status.HTTP_201_CREATED,
        )


class DecideManagerProposalView(APIView):
    """
    Human-in-the-Loop approval or rejection of an AI Manager proposal.
    """
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        try:
            proposal = ManagerProposal.objects.get(pk=pk)
        except ManagerProposal.DoesNotExist:
            return Response({'error': 'Proposition introuvable.'}, status=status.HTTP_404_NOT_FOUND)

        if proposal.status != ManagerProposal.Status.PENDING:
            return Response(
                {'error': 'Cette proposition a déjà été traitée.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ManagerDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        proposal.status = serializer.validated_data['decision']
        proposal.manager_notes = serializer.validated_data.get('manager_notes', '')
        proposal.reviewed_by = request.user
        proposal.reviewed_at = timezone.now()
        proposal.save(update_fields=['status', 'manager_notes', 'reviewed_by', 'reviewed_at'])

        return Response({
            'message': 'Décision enregistrée avec succès.',
            'proposal': ManagerProposalSerializer(proposal).data,
        })
