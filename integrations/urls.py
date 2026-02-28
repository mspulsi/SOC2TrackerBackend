from django.urls import path
from .views import (
    IntegrationListView,
    IntegrationDetailView,
    IntegrationConnectView,
    IntegrationDisconnectView,
    IntegrationSyncView,
    IntegrationSyncStatusView,
    OAuthCallbackView,
    WebhookView,
)

urlpatterns = [
    path('integrations/', IntegrationListView.as_view(), name='integration-list'),
    path('integrations/<str:integration_id>/', IntegrationDetailView.as_view(), name='integration-detail'),
    path('integrations/<str:integration_id>/connect/', IntegrationConnectView.as_view(), name='integration-connect'),
    path('integrations/<str:integration_id>/disconnect/', IntegrationDisconnectView.as_view(), name='integration-disconnect'),
    path('integrations/<str:integration_id>/sync/', IntegrationSyncView.as_view(), name='integration-sync'),
    path('integrations/<str:integration_id>/sync-status/', IntegrationSyncStatusView.as_view(), name='integration-sync-status'),
    path('integrations/oauth/callback/<str:integration_id>/', OAuthCallbackView.as_view(), name='oauth-callback'),
    path('webhooks/<str:integration_id>/', WebhookView.as_view(), name='webhook'),
]
