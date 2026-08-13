from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from accounts.permissions import IsOwnerOrStaff

from .models import Review
from .serializers import ReviewSerializer


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrStaff]

    def get_queryset(self):
        qs = Review.objects.select_related("user", "product", "product__category")
        product = self.request.query_params.get("product")
        if product:
            qs = qs.filter(product__slug=product)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAuthenticatedOrReadOnly(), IsOwnerOrStaff()]
        return [IsAuthenticatedOrReadOnly()]
