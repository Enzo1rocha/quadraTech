from rest_framework.routers import DefaultRouter
from .views import ClassViewSet, ClassShiftViewSet

router = DefaultRouter()
router.register(r'classes', ClassViewSet, basename='class')
router.register(r'class-shifts', ClassShiftViewSet, basename='class-shift')

urlpatterns = router.urls
