import json
from unittest import mock

import groq
import yt_dlp
from django.test import SimpleTestCase, TestCase, override_settings

from api.models import Recipe

from .captions import CaptionError, fetch_caption, fetch_captions
from .recipe_parser import ParsedRecipe, RecipeParseError, parse_caption
from .save_caption import _save_caption


class CaptionTests(SimpleTestCase):
    """fetch_caption with yt-dlp mocked out, so no network is needed."""

    def mock_ydl(self, info=None, error=None):
        ydl = mock.MagicMock()
        ydl.__enter__.return_value = ydl
        if error:
            ydl.extract_info.side_effect = error
        else:
            ydl.extract_info.return_value = info
        patcher = mock.patch('tasks.captions.yt_dlp.YoutubeDL', return_value=ydl)
        patcher.start()
        self.addCleanup(patcher.stop)
        return ydl

    async def test_returns_description_without_downloading(self):
        ydl = self.mock_ydl({'description': '  Crispy rice salad  ', 'title': 'Video'})
        url = 'https://www.tiktok.com/@cook/video/123'
        self.assertEqual(await fetch_caption(url), 'Crispy rice salad')
        ydl.extract_info.assert_called_once_with(url, download=False)

    async def test_falls_back_to_title(self):
        self.mock_ydl({'description': None, 'title': 'Lemon pasta'})
        caption = await fetch_caption('https://www.instagram.com/reel/abc/')
        self.assertEqual(caption, 'Lemon pasta')

    async def test_rejects_other_sites(self):
        ydl = self.mock_ydl({'description': 'x'})
        for url in [
            'https://www.youtube.com/watch?v=1',
            'https://notinstagram.com/reel/abc/',
            'https://instagram.com.evil.example/reel/abc/',
            'file:///etc/passwd',
        ]:
            with self.subTest(url=url), self.assertRaises(CaptionError):
                await fetch_caption(url)
        ydl.extract_info.assert_not_called()

    async def test_download_error_becomes_caption_error(self):
        self.mock_ydl(error=yt_dlp.utils.DownloadError('Private video'))
        with self.assertRaisesMessage(CaptionError, 'Private video'):
            await fetch_caption('https://vm.tiktok.com/ZMabc/')

    async def test_fetch_captions_keeps_failures_in_place(self):
        self.mock_ydl({'description': 'Tacos'})
        results = await fetch_captions(
            ['https://www.tiktok.com/@a/video/1', 'https://example.com/x']
        )
        self.assertEqual(results[0], 'Tacos')
        self.assertIsInstance(results[1], CaptionError)


@override_settings(GROQ_API_KEY='')
class SaveCaptionTests(TestCase):
    """The background task's body, run on the test's own thread."""

    def setUp(self):
        self.recipe = Recipe.objects.create(
            name='Tacos', tag='Beef', minutes=30, difficulty='easy',
            url='https://www.tiktok.com/@cook/video/123',
        )
        # The task closes its thread's connection; here that's the test's own.
        patcher = mock.patch('tasks.save_caption.connection')
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_saves_the_caption(self):
        with mock.patch('tasks.save_caption.fetch_caption', mock.AsyncMock(return_value='Beef tacos')):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, 'Beef tacos')

    def test_failure_leaves_caption_empty(self):
        failing = mock.AsyncMock(side_effect=CaptionError('Private video'))
        with mock.patch('tasks.save_caption.fetch_caption', failing), self.assertLogs('tasks.save_caption', 'WARNING'):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, '')

    @override_settings(GROQ_API_KEY='test-key')
    def test_parses_the_caption(self):
        parsed = ParsedRecipe(
            ingredients=[{'name': 'beef mince', 'amount': 500, 'unit': 'g'}],
            steps=['Brown the beef.'],
            servings=4,
        )
        with mock.patch('tasks.save_caption.fetch_caption', mock.AsyncMock(return_value='Beef tacos')), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption', return_value=parsed) as parse:
            _save_caption(self.recipe.pk, self.recipe.url)
        parse.assert_called_once_with('Beef tacos')
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, 'Beef tacos')
        self.assertEqual(self.recipe.ingredients, parsed.ingredients)
        self.assertEqual(self.recipe.steps, ['Brown the beef.'])
        self.assertEqual(self.recipe.servings, 4)

    def test_skips_parsing_without_groq_key(self):
        with mock.patch('tasks.save_caption.fetch_caption', mock.AsyncMock(return_value='Beef tacos')), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption') as parse:
            _save_caption(self.recipe.pk, self.recipe.url)
        parse.assert_not_called()

    @override_settings(GROQ_API_KEY='test-key')
    def test_parse_failure_keeps_the_caption(self):
        failing = mock.Mock(side_effect=RecipeParseError('rate limited'))
        with mock.patch('tasks.save_caption.fetch_caption', mock.AsyncMock(return_value='Beef tacos')), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption', failing), \
                self.assertLogs('tasks.save_caption', 'WARNING'):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, 'Beef tacos')
        self.assertEqual(self.recipe.ingredients, [])


@override_settings(GROQ_API_KEY='test-key', GROQ_MODEL='test-model')
class ParseCaptionTests(SimpleTestCase):
    """parse_caption with the Groq client mocked out, so no network is needed."""

    def mock_groq(self, content=None, error=None):
        client = mock.MagicMock()
        create = client.chat.completions.create
        if error:
            create.side_effect = error
        else:
            create.return_value.choices = [mock.Mock(message=mock.Mock(content=content))]
        patcher = mock.patch('tasks.recipe_parser.Groq', return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return create

    def test_asks_for_the_recipe_schema(self):
        create = self.mock_groq(json.dumps({
            'ingredients': [{'name': ' rice ', 'amount': 2, 'unit': 'cups'}],
            'steps': ['Cook the rice.'],
            'servings': 2,
        }))
        parsed = parse_caption('Crispy rice salad: 2 cups rice...')
        self.assertEqual(parsed.ingredients, [{'name': 'rice', 'amount': 2, 'unit': 'cups'}])
        self.assertEqual(parsed.steps, ['Cook the rice.'])
        self.assertEqual(parsed.servings, 2)
        kwargs = create.call_args.kwargs
        self.assertEqual(kwargs['model'], 'test-model')
        self.assertEqual(kwargs['response_format']['type'], 'json_schema')
        self.assertTrue(kwargs['response_format']['json_schema']['strict'])
        self.assertEqual(kwargs['messages'][-1], {'role': 'user', 'content': 'Crispy rice salad: 2 cups rice...'})

    def test_drops_empty_and_invalid_values(self):
        self.mock_groq(json.dumps({
            'ingredients': [
                {'name': 'salt', 'amount': None, 'unit': ''},
                {'name': '  ', 'amount': 1, 'unit': 'g'},
                {'name': 'eggs', 'amount': -2, 'unit': ''},
            ],
            'steps': ['Whisk.', '  '],
            'servings': 0,
        }))
        parsed = parse_caption('Eggs')
        self.assertEqual(parsed.ingredients, [
            {'name': 'salt', 'amount': None, 'unit': ''},
            {'name': 'eggs', 'amount': None, 'unit': ''},
        ])
        self.assertEqual(parsed.steps, ['Whisk.'])
        self.assertIsNone(parsed.servings)

    def test_empty_caption_skips_groq(self):
        create = self.mock_groq('{}')
        self.assertEqual(parse_caption('  '), ParsedRecipe())
        create.assert_not_called()

    def test_groq_error_becomes_parse_error(self):
        self.mock_groq(error=groq.APIConnectionError(request=mock.Mock()))
        with self.assertRaises(RecipeParseError):
            parse_caption('Tacos')

    def test_invalid_json_becomes_parse_error(self):
        self.mock_groq('not json')
        with self.assertRaisesMessage(RecipeParseError, 'invalid JSON'):
            parse_caption('Tacos')
