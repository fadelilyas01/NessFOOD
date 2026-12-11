from django.urls import path
from .views import (
    ContactView,
    ManagerProposalListView,
    GenerateManagerProposalView,
    DecideManagerProposalView,
)

urlpatterns = [
    path('contact/', ContactView.as_view(), name='contact'),
    path('manager/proposals/', ManagerProposalListView.as_view(), name='manager_proposals'),
    path('manager/proposals/generate/', GenerateManagerProposalView.as_view(), name='manager_proposals_generate'),
    path('manager/proposals/<int:pk>/decide/', DecideManagerProposalView.as_view(), name='manager_proposals_decide'),
]
