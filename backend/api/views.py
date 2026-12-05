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
