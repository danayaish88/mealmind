from django.urls import path

from . import views

urlpatterns = [
    path('health/', views.health, name='health'),
    path('me/', views.me, name='me'),
    path('me/saved-recipes/', views.saved_recipes, name='saved-recipes'),
]
