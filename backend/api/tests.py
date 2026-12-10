import time
import uuid
from unittest import mock

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Recipe, SavedRecipe

SUPABASE_URL = 'https://example-project.supabase.co'
ISSUER = f'{SUPABASE_URL}/auth/v1'


class FakeSigningKey:
    def __init__(self, key):
        self.key = key


@override_settings(SUPABASE_URL=SUPABASE_URL, ALLOWED_HOSTS=['testserver'])
class SupabaseTestCase(APITestCase):
    """Signs tokens with a local key and stands in for Supabase's JWKS."""

    def setUp(self):
        self.private_key = ec.generate_private_key(ec.SECP256R1())
        jwks_client = mock.Mock()
        jwks_client.get_signing_key_from_jwt.return_value = FakeSigningKey(
            self.private_key.public_key()
        )
        patcher = mock.patch('api.authentication.get_jwks_client', return_value=jwks_client)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.user_id = str(uuid.uuid4())

    def make_token(self, key=None, **overrides):
        claims = {
            'sub': self.user_id,
            'email': 'cook@example.com',
            'aud': 'authenticated',
            'iss': ISSUER,
            'role': 'authenticated',
            'exp': int(time.time()) + 3600,
        }
        claims.update(overrides)
        return jwt.encode(claims, key or self.private_key, algorithm='ES256')


class SupabaseAuthTests(SupabaseTestCase):
    def get_me(self, token):
        return self.client.get('/api/me/', HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_valid_token_creates_and_returns_user(self):
        response = self.get_me(self.make_token())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'id': self.user_id, 'email': 'cook@example.com'})
        self.assertTrue(get_user_model().objects.filter(username=self.user_id).exists())

    def test_email_change_is_synced(self):
        self.get_me(self.make_token())
        self.get_me(self.make_token(email='new@example.com'))
        self.assertEqual(
            get_user_model().objects.get(username=self.user_id).email, 'new@example.com'
        )

    def test_missing_token_is_rejected(self):
        self.assertEqual(self.client.get('/api/me/').status_code, 401)

    def test_expired_token_is_rejected(self):
        self.assertEqual(self.get_me(self.make_token(exp=int(time.time()) - 10)).status_code, 401)

    def test_wrong_audience_is_rejected(self):
        self.assertEqual(self.get_me(self.make_token(aud='anon')).status_code, 401)

    def test_wrong_issuer_is_rejected(self):
        token = self.make_token(iss='https://other.supabase.co/auth/v1')
        self.assertEqual(self.get_me(token).status_code, 401)

    def test_token_signed_with_other_key_is_rejected(self):
        other_key = ec.generate_private_key(ec.SECP256R1())
        self.assertEqual(self.get_me(self.make_token(key=other_key)).status_code, 401)

    def test_inactive_user_is_rejected(self):
        get_user_model().objects.create(username=self.user_id, is_active=False)
        self.assertEqual(self.get_me(self.make_token()).status_code, 401)

    def test_health_is_public(self):
        self.assertEqual(self.client.get('/api/health/').status_code, 200)


class SavedRecipesTests(SupabaseTestCase):
    """GET /api/me/saved-recipes/ returns only the signed-in cook's saves."""

    def get_saved(self):
        return self.client.get(
            '/api/me/saved-recipes/', HTTP_AUTHORIZATION=f'Bearer {self.make_token()}'
        )

    def test_saved_recipes_require_sign_in(self):
        self.assertEqual(self.client.get('/api/me/saved-recipes/').status_code, 401)

    def test_saved_recipes_lists_only_own_saves_newest_first(self):
        cook = get_user_model().objects.create(username=self.user_id)
        other = get_user_model().objects.create(username=str(uuid.uuid4()))
        pizza = Recipe.objects.create(name='Margherita pizza', tag='Veggie', minutes=40, difficulty='easy')
        stew = Recipe.objects.create(
            name='Lamb stew', tag='Meat', minutes=120, difficulty='medium',
            url='https://www.tiktok.com/@cook/video/123',
        )
        kofta = Recipe.objects.create(name='Kofta', tag='Kofta', minutes=30, difficulty='medium')
        SavedRecipe.objects.create(user=cook, recipe=pizza)
        SavedRecipe.objects.create(user=cook, recipe=stew)
        SavedRecipe.objects.create(user=other, recipe=kofta)

        response = self.get_saved()
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual([r['name'] for r in body], ['Lamb stew', 'Margherita pizza'])
        self.assertEqual(
            {k: v for k, v in body[0].items() if k != 'saved_at'},
            {
                'id': stew.id,
                'name': 'Lamb stew',
                'tag': 'Meat',
                'minutes': 120,
                'difficulty': 'medium',
                'url': 'https://www.tiktok.com/@cook/video/123',
            },
        )

    def test_saved_recipes_empty_for_new_cook(self):
        self.assertEqual(self.get_saved().json(), [])
