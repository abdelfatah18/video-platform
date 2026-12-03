from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsStaffOrReadOnly

from .models import Category
from .serializers import CategorySerializer


class CategoryListCreateView(APIView):
    permission_classes = [IsStaffOrReadOnly]

    def get(self, request):
        categories = Category.objects.filter(
            is_active=True
        )

        serializer = CategorySerializer(
            categories,
            many=True,
            context={"request": request},
        )

        return Response(serializer.data)

    def post(self, request):
        serializer = CategorySerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            category = serializer.save()

            return Response(
                CategorySerializer(
                    category,
                    context={"request": request},
                ).data,
                status=status.HTTP_201_CREATED,
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

class CategoryDetailView(APIView):
    permission_classes = [IsStaffOrReadOnly]

    def get(self, request, slug):
        category = get_object_or_404(Category, slug=slug, is_active=True)
        return Response(
            CategorySerializer(category, context={"request": request}).data
        )
