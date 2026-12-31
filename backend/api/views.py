from django.db import connection, transaction
from django.db.models import F
from rest_framework import mixins, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from tasks import save_caption_in_background

from .models import Recipe, SavedRecipe
from .serializers import RecipeSerializer


@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    """Simple health check that also verifies the database connection."""
    try:
        connection.ensure_connection()
        db_ok = True
    except Exception:
        db_ok = False
    return Response({'status': 'ok', 'database': 'ok' if db_ok else 'unavailable'})


@api_view(['GET'])
def me(request):
    """Return the signed-in user. Requires a Supabase access token."""
    return Response({'id': request.user.username, 'email': request.user.email})


class RecipeViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """The signed-in cook's saved recipes, most recently saved first.

    POST creates a recipe and saves it for the cook, then reads its post's
    video and caption in the background (ingredients and steps are [] in the response and
    are filled in later). A `url` alone is enough: the name, tag, minutes and difficulty the
    cook leaves out are filled in from the post. A recipe the cook hasn't
    saved is a 404.

    PUT /api/me/recipes/<id>/favorite/ marks the recipe as one of the cook's
    favourites and DELETE unmarks it; both answer with the recipe.
    """

    serializer_class = RecipeSerializer

    def get_queryset(self):
        # Filtering before annotating makes saved_at come from this cook's save.
        return (
            Recipe.objects.filter(saves__user=self.request.user)
            .annotate(saved_at=F('saves__saved_at'), favorite=F('saves__favorite'))
            .order_by('-saved_at', '-saves__id')
        )

    def perform_create(self, serializer):
        with transaction.atomic():
            recipe = serializer.save()
            save = SavedRecipe.objects.create(user=self.request.user, recipe=recipe)
            if recipe.url:
                # Only once the recipe is committed, so the task can find it.
                transaction.on_commit(
                    lambda: save_caption_in_background(recipe.pk, recipe.url)
                )
        recipe.saved_at = save.saved_at

    @action(detail=True, methods=['put', 'delete'])
    def favorite(self, request, pk=None):
        recipe = self.get_object()
        recipe.favorite = request.method == 'PUT'
        SavedRecipe.objects.filter(user=request.user, recipe=recipe).update(favorite=recipe.favorite)
        return Response(self.get_serializer(recipe).data)

    def get_success_headers(self, data):
        # DRF would put the recipe's `url` (its source post) in Location.
        return {}
