from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsStaff

from . import services
from .models import SocialAccount
from .providers import PROVIDERS, get_provider
from .providers.base import ProviderError
from .serializers import PublicSocialLinkSerializer, SocialAccountSerializer


class ProviderListView(APIView):
    """Which platforms can be connected and which are configured."""

    permission_classes = [IsStaff]

    def get(self, request):
        oauth = [
            {
                "platform": p.platform,
                "label": p.label,
                "oauth_supported": True,
                "configured": p.is_configured(),
            }
            for p in PROVIDERS.values()
        ]
        manual = [
            {
                "platform": value,
                "label": label,
                "oauth_supported": False,
                "configured": True,
            }
            for value, label in SocialAccount.Platform.choices
            if value not in PROVIDERS
        ]
        return Response(oauth + manual)


class ConnectStartView(APIView):
    """Returns the provider URL the creator must open to authorise access."""

    permission_classes = [IsStaff]

    def post(self, request, platform):
        try:
            provider = get_provider(platform)
        except ProviderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if not provider.is_configured():
            return Response(
                {"detail": f"{provider.label} credentials are not configured on the server."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        state = services.make_state(request.user, platform)
        url = provider.authorization_url(state, services.build_redirect_uri(platform))
        return Response({"authorization_url": url})


class ConnectCallbackView(APIView):
    """Target of the provider redirect. Identity comes from the signed state."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def _finish(self, platform, ok, message=""):
        if settings.FRONTEND_URL:
            query = urlencode(
                {"platform": platform, "status": "connected" if ok else "error", "message": message}
            )
            return HttpResponseRedirect(
                f"{settings.FRONTEND_URL.rstrip('/')}/admin/social?{query}"
            )
        body = {"platform": platform, "status": "connected" if ok else "error", "message": message}
        return Response(body, status=status.HTTP_200_OK if ok else status.HTTP_400_BAD_REQUEST)

    def get(self, request, platform):
        if request.query_params.get("error"):
            return self._finish(platform, False, request.query_params["error"])
        code = request.query_params.get("code", "")
        state = request.query_params.get("state", "")
        if not code or not state:
            return self._finish(platform, False, "Missing code or state.")
        try:
            user = services.read_state(state, platform)
            services.connect_account(user, platform, code)
        except ProviderError as exc:
            return self._finish(platform, False, str(exc))
        return self._finish(platform, True)


class AccountListCreateView(generics.ListCreateAPIView):
    """Staff: list accounts / add a manual (link-only) account."""

    serializer_class = SocialAccountSerializer
    permission_classes = [IsStaff]
    queryset = SocialAccount.objects.all()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class AccountDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Disconnecting deletes the account; already imported videos are kept."""

    serializer_class = SocialAccountSerializer
    permission_classes = [IsStaff]
    queryset = SocialAccount.objects.all()


class AccountSyncView(APIView):
    permission_classes = [IsStaff]

    def post(self, request, pk):
        account = get_object_or_404(SocialAccount, pk=pk)
        try:
            result = services.sync_account(account)
        except ProviderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response({"created": result.created, "updated": result.updated})


class PublicLinksView(generics.ListAPIView):
    """Public: the creator's active social pages, shown on the site."""

    serializer_class = PublicSocialLinkSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        return SocialAccount.objects.filter(is_active=True).exclude(profile_url="")
