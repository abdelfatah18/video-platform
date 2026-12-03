from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsStaffOrReadOnly

from .models import Tag
from .serializers import TagSerializer


class TagListCreateView(APIView):
    permission_classes = [IsStaffOrReadOnly]

    def get(self, request):
        tags = Tag.objects.all()

        serializer = TagSerializer(
            tags,
            many=True,
            context={"request": request},
        )

        return Response(serializer.data)

    def post(self, request):
        serializer = TagSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            tag = serializer.save()

            return Response(
                TagSerializer(
                    tag,
                    context={"request": request},
                ).data,
                status=status.HTTP_201_CREATED,
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )