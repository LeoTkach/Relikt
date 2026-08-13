from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.viewsets import ModelViewSet

from accounts.permissions import IsOwnerOrStaff

from .models import Review
from .permissions import HasPurchasedProduct
from .serializers import ReviewSerializer


class ReviewViewSet(ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrStaff, HasPurchasedProduct]

    def get_queryset(self):
        qs = Review.objects.select_related("user", "product", "product__category")
        product = self.request.query_params.get("product")
        if product:
            qs = qs.filter(product__slug=product)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
