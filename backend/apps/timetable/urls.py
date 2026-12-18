from rest_framework.routers import DefaultRouter
from .views import ClassroomViewSet, ScheduledClassViewSet

router = DefaultRouter()
router.register('classrooms', ClassroomViewSet)
router.register('scheduled-classes', ScheduledClassViewSet)
urlpatterns = router.urls
