from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .selectors import list_active_announcements
from .serializers import AnnouncementSerializer


class AnnouncementListView(APIView):
    """Публичный список активных объявлений."""

    permission_classes = [AllowAny]

    def get(self, request):
        announcements = list_active_announcements()
        data = AnnouncementSerializer(announcements, many=True).data
        return Response(data)