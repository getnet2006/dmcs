from rest_framework.routers import DefaultRouter
from .views import ConsumerViewSet

router = DefaultRouter()
router.register("", ConsumerViewSet, basename="consumer")

urlpatterns = router.urls
