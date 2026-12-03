from django.urls import path

from .views import (
    AccountDetailView,
    AccountListCreateView,
    AccountSyncView,
    ConnectCallbackView,
    ConnectStartView,
    ProviderListView,
    PublicLinksView,
)

urlpatterns = [
    path("social/providers/", ProviderListView.as_view(), name="social-providers"),
    path("social/links/", PublicLinksView.as_view(), name="social-links"),
    path("social/connect/<str:platform>/", ConnectStartView.as_view(), name="social-connect"),
    path("social/callback/<str:platform>/", ConnectCallbackView.as_view(), name="social-callback"),
    path("social/accounts/", AccountListCreateView.as_view(), name="social-accounts"),
    path("social/accounts/<int:pk>/", AccountDetailView.as_view(), name="social-account-detail"),
    path("social/accounts/<int:pk>/sync/", AccountSyncView.as_view(), name="social-account-sync"),
]
