"""
URL patterns for problems app.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProblemViewSet

router = DefaultRouter()
router.register(r'', ProblemViewSet, basename='problem')

urlpatterns = router.urls

