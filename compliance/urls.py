from django.urls import path
from .views import (
    IntegrationChecksView,
    AllChecksView,
    RunCheckView,
    AcknowledgeCheckView,
)

urlpatterns = [
    path('integrations/<str:integration_id>/checks/', IntegrationChecksView.as_view(), name='integration-checks'),
    path('checks/', AllChecksView.as_view(), name='all-checks'),
    path('checks/<str:check_id>/run/', RunCheckView.as_view(), name='run-check'),
    path('checks/<str:check_id>/acknowledge/', AcknowledgeCheckView.as_view(), name='acknowledge-check'),
]
