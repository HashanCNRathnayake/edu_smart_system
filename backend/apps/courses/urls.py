from rest_framework.routers import DefaultRouter
from .views import CourseViewSet, BatchViewSet, EnrolmentViewSet

router = DefaultRouter()
router.register('courses', CourseViewSet)
router.register('batches', BatchViewSet)
router.register('enrolments', EnrolmentViewSet)
urlpatterns = router.urls
