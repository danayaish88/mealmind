import json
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


class RecipesTests(SupabaseTestCase):
    """/api/me/recipes/ lists, shows and creates the signed-in cook's recipes."""

    def auth(self):
        return {'HTTP_AUTHORIZATION': f'Bearer {self.make_token()}'}

    def get_recipes(self):
        return self.client.get('/api/me/recipes/', **self.auth())

    def test_recipes_require_sign_in(self):
        self.assertEqual(self.client.get('/api/me/recipes/').status_code, 401)
        self.assertEqual(self.client.post('/api/me/recipes/', {}).status_code, 401)
        self.assertEqual(self.client.get('/api/me/recipes/1/').status_code, 401)
        self.assertEqual(self.client.put('/api/me/recipes/1/favorite/').status_code, 401)

    def test_recipes_lists_only_own_saves_newest_first(self):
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

        response = self.get_recipes()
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
                'ingredients': [],
                'steps': [],
                'servings': None,
                'favorite': False,
            },
        )

    def test_recipes_empty_for_new_cook(self):
        self.assertEqual(self.get_recipes().json(), [])

    def test_recipe_detail_returns_own_recipe(self):
        cook = get_user_model().objects.create(username=self.user_id)
        pizza = Recipe.objects.create(name='Margherita pizza', tag='Veggie', minutes=40, difficulty='easy')
        SavedRecipe.objects.create(user=cook, recipe=pizza)

        response = self.client.get(f'/api/me/recipes/{pizza.id}/', **self.auth())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['name'], 'Margherita pizza')
        self.assertIn('saved_at', response.json())

    def test_recipe_detail_response(self):
        cook = get_user_model().objects.create(username=self.user_id)
        other = get_user_model().objects.create(username=str(uuid.uuid4()))
        stew = Recipe.objects.create(
            name='Lamb stew', tag='Meat', minutes=120, difficulty='medium',
            url='https://www.tiktok.com/@cook/video/123',
            caption='Slow-cooked lamb stew #dinner',
            ingredients=[
                {'name': 'lamb shoulder', 'amount': 1.0, 'amount_max': None, 'unit': 'kg', 'part': 'Stew'},
                {'name': 'olive oil', 'amount': 2.0, 'amount_max': 3.0, 'unit': 'tbsp', 'part': ''},
            ],
            steps=[{'text': 'Brown the lamb.', 'part': 'Stew'}, {'text': 'Simmer for two hours.', 'part': ''}],
            servings=4,
        )
        mine = SavedRecipe.objects.create(user=cook, recipe=stew, favorite=True)
        SavedRecipe.objects.create(user=other, recipe=stew)

        response = self.client.get(f'/api/me/recipes/{stew.id}/', **self.auth())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                'id': stew.id,
                'name': 'Lamb stew',
                'tag': 'Meat',
                'minutes': 120,
                'difficulty': 'medium',
                'url': 'https://www.tiktok.com/@cook/video/123',
                'ingredients': [
                    {'name': 'lamb shoulder', 'amount': 1.0, 'amount_max': None, 'unit': 'kg', 'part': 'Stew'},
                    {'name': 'olive oil', 'amount': 2.0, 'amount_max': 3.0, 'unit': 'tbsp', 'part': ''},
                ],
                'steps': [{'text': 'Brown the lamb.', 'part': 'Stew'}, {'text': 'Simmer for two hours.', 'part': ''}],
                'servings': 4,
                'saved_at': mine.saved_at.isoformat().replace('+00:00', 'Z'),
                'favorite': True,
            },
        )

    def test_recipe_detail_hides_other_cooks_recipes(self):
        other = get_user_model().objects.create(username=str(uuid.uuid4()))
        kofta = Recipe.objects.create(name='Kofta', tag='Kofta', minutes=30, difficulty='medium')
        SavedRecipe.objects.create(user=other, recipe=kofta)

        self.assertEqual(self.client.get(f'/api/me/recipes/{kofta.id}/', **self.auth()).status_code, 404)
        self.assertEqual(self.client.get('/api/me/recipes/999999/', **self.auth()).status_code, 404)

    def test_create_recipe_saves_it_for_the_cook(self):
        response = self.client.post(
            '/api/me/recipes/',
            {'name': 'Shakshuka', 'tag': 'Eggs', 'minutes': 25, 'difficulty': 'easy'},
            format='json',
            **self.auth(),
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(
            {k: v for k, v in body.items() if k not in ('id', 'saved_at')},
            {'name': 'Shakshuka', 'tag': 'Eggs', 'minutes': 25, 'difficulty': 'easy', 'url': '',
             'ingredients': [], 'steps': [], 'servings': None},
        )
        self.assertTrue(
            SavedRecipe.objects.filter(user__username=self.user_id, recipe_id=body['id']).exists()
        )
        self.assertEqual([r['id'] for r in self.get_recipes().json()], [body['id']])

    def test_create_recipe_reads_caption_in_background(self):
        url = 'https://www.tiktok.com/@cook/video/123'
        with mock.patch('api.views.save_caption_in_background') as start:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    '/api/me/recipes/',
                    {'name': 'Tacos', 'tag': 'Beef', 'minutes': 30, 'difficulty': 'easy',
                     'url': url},
                    format='json',
                    **self.auth(),
                )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('caption', response.json())
        start.assert_called_once_with(response.json()['id'], url)

    def test_create_recipe_without_url_reads_no_caption(self):
        with mock.patch('api.views.save_caption_in_background') as start:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    '/api/me/recipes/',
                    {'name': 'Tacos', 'tag': 'Beef', 'minutes': 30, 'difficulty': 'easy'},
                    format='json',
                    **self.auth(),
                )
        self.assertEqual(response.status_code, 201)
        start.assert_not_called()

    def test_create_recipe_rejects_invalid_data(self):
        response = self.client.post(
            '/api/me/recipes/',
            {'name': 'Eggs', 'tag': 'Eggs', 'minutes': -5, 'difficulty': 'impossible', 'url': 'not a link'},
            format='json',
            **self.auth(),
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {'minutes', 'difficulty', 'url'})

    def test_create_recipe_from_just_a_link(self):
        url = 'https://www.instagram.com/reel/abc/'
        with mock.patch('api.views.save_caption_in_background') as start:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post('/api/me/recipes/', {'url': url}, format='json', **self.auth())
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(
            {k: body[k] for k in ('name', 'tag', 'minutes', 'difficulty', 'url')},
            {'name': '', 'tag': '', 'minutes': None, 'difficulty': '', 'url': url},
        )
        start.assert_called_once_with(body['id'], url)

    def test_create_recipe_needs_a_name_or_a_link(self):
        response = self.client.post('/api/me/recipes/', {'name': '  ', 'tag': 'Eggs'}, format='json', **self.auth())
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {'name'})
        self.assertFalse(Recipe.objects.exists())

    def test_saved_at_is_the_cooks_own_save(self):
        cook = get_user_model().objects.create(username=self.user_id)
        other = get_user_model().objects.create(username=str(uuid.uuid4()))
        pizza = Recipe.objects.create(name='Margherita pizza', tag='Veggie', minutes=40, difficulty='easy')
        mine = SavedRecipe.objects.create(user=cook, recipe=pizza)
        SavedRecipe.objects.create(user=other, recipe=pizza)

        body = self.get_recipes().json()
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]['saved_at'], mine.saved_at.isoformat().replace('+00:00', 'Z'))

    def test_favorite_marks_and_unmarks_the_cooks_save(self):
        cook = get_user_model().objects.create(username=self.user_id)
        pizza = Recipe.objects.create(name='Margherita pizza')
        save = SavedRecipe.objects.create(user=cook, recipe=pizza)

        response = self.client.put(f'/api/me/recipes/{pizza.id}/favorite/', **self.auth())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], pizza.id)
        self.assertIs(response.json()['favorite'], True)
        save.refresh_from_db()
        self.assertTrue(save.favorite)
        self.assertIs(self.client.get(f'/api/me/recipes/{pizza.id}/', **self.auth()).json()['favorite'], True)

        response = self.client.delete(f'/api/me/recipes/{pizza.id}/favorite/', **self.auth())
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()['favorite'], False)
        save.refresh_from_db()
        self.assertFalse(save.favorite)

    def test_favorite_is_each_cooks_own(self):
        cook = get_user_model().objects.create(username=self.user_id)
        other = get_user_model().objects.create(username=str(uuid.uuid4()))
        pizza = Recipe.objects.create(name='Margherita pizza')
        SavedRecipe.objects.create(user=cook, recipe=pizza)
        theirs = SavedRecipe.objects.create(user=other, recipe=pizza, favorite=True)

        self.assertIs(self.get_recipes().json()[0]['favorite'], False)
        self.client.put(f'/api/me/recipes/{pizza.id}/favorite/', **self.auth())
        self.client.delete(f'/api/me/recipes/{pizza.id}/favorite/', **self.auth())
        theirs.refresh_from_db()
        self.assertTrue(theirs.favorite)

    def test_favorite_needs_the_recipe_saved(self):
        other = get_user_model().objects.create(username=str(uuid.uuid4()))
        kofta = Recipe.objects.create(name='Kofta')
        SavedRecipe.objects.create(user=other, recipe=kofta)

        self.assertEqual(self.client.put(f'/api/me/recipes/{kofta.id}/favorite/', **self.auth()).status_code, 404)
        self.assertEqual(self.client.put('/api/me/recipes/999999/favorite/', **self.auth()).status_code, 404)
