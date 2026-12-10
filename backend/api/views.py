from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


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


@api_view(['GET'])
def saved_recipes(request):
    """The signed-in cook's saved recipes, most recently saved first."""
    saves = request.user.saved_recipes.select_related('recipe')
    return Response([
        {
            'id': save.recipe.id,
            'name': save.recipe.name,
            'tag': save.recipe.tag,
            'minutes': save.recipe.minutes,
            'difficulty': save.recipe.difficulty,
            'url': save.recipe.url,
            'saved_at': save.saved_at,
        }
        for save in saves
    ])
