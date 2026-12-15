from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register('me/recipes', views.RecipeViewSet, basename='recipe')

urlpatterns = [
    path('health/', views.health, name='health'),
    path('me/', views.me, name='me'),
    *router.urls,
]
