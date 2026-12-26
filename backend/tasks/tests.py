import json
from pathlib import Path
from unittest import mock

import groq
import yt_dlp
from django.test import SimpleTestCase, TestCase, override_settings

from ai_providers import GroqProvider, get_provider
from api.models import Recipe

from .fetch_caption import fetch_caption, fetch_captions
from .fetch_video import MAX_DURATION, downloaded_video
from .recipe_parser import ParsedRecipe, parse_caption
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
        patcher = mock.patch('tasks.fetch_caption.yt_dlp.YoutubeDL', return_value=ydl)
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
            with self.subTest(url=url), self.assertLogs('tasks.fetch_caption', 'WARNING'):
                self.assertEqual(await fetch_caption(url), '')
        ydl.extract_info.assert_not_called()

    async def test_download_error_is_logged(self):
        self.mock_ydl(error=yt_dlp.utils.DownloadError('Private video'))
        with self.assertLogs('tasks.fetch_caption', 'WARNING') as logs:
            self.assertEqual(await fetch_caption('https://vm.tiktok.com/ZMabc/'), '')
        self.assertIn('Private video', logs.output[0])

    async def test_fetch_captions_keeps_failures_in_place(self):
        self.mock_ydl({'description': 'Tacos'})
        with self.assertLogs('tasks.fetch_caption', 'WARNING'):
            results = await fetch_captions(
                ['https://www.tiktok.com/@a/video/1', 'https://example.com/x']
            )
        self.assertEqual(results, ['Tacos', ''])


class DownloadedVideoTests(SimpleTestCase):
    """downloaded_video with yt-dlp mocked out: the fake writes a small file."""

    url = 'https://www.tiktok.com/@cook/video/123'

    def mock_ydl(self, info=None, error=None, writes_file=True):
        """Fake YoutubeDL. Like the real one, it applies match_filter and skips silently."""
        def build(options):
            def extract_info(url, download):
                if error:
                    raise error
                result = dict(info or {})
                if writes_file and options['match_filter'](result, incomplete=False) is None:
                    path = Path(options['paths']['home']) / 'video.mp4'
                    path.write_bytes(b'video')
                    result['requested_downloads'] = [{'filepath': str(path)}]
                return result

            ydl = mock.MagicMock()
            ydl.__enter__.return_value = ydl
            ydl.extract_info.side_effect = extract_info
            return ydl

        patcher = mock.patch('tasks.fetch_video.yt_dlp.YoutubeDL', side_effect=build)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def assert_no_video(self, url=None):
        with self.assertLogs('tasks.fetch_video', 'WARNING') as logs:
            with downloaded_video(url or self.url) as video:
                self.assertIsNone(video)
        return logs.output[0]

    def test_deletes_the_file_afterwards(self):
        self.mock_ydl({'duration': 42})
        with downloaded_video(self.url) as video:
            self.assertEqual(video.path.read_bytes(), b'video')
            self.assertEqual(video.duration, 42)
        self.assertFalse(video.path.parent.exists())

    def test_deletes_the_file_after_an_error(self):
        self.mock_ydl({'duration': 42})
        with self.assertRaisesMessage(RuntimeError, 'boom'):
            with downloaded_video(self.url) as video:
                raise RuntimeError('boom')
        self.assertFalse(video.path.parent.exists())

    def test_skips_long_videos(self):
        self.mock_ydl({'duration': MAX_DURATION + 1})
        self.assert_no_video()

    def test_accepts_an_unknown_duration(self):
        self.mock_ydl({})
        with downloaded_video(self.url) as video:
            self.assertIsNone(video.duration)

    def test_post_without_a_video(self):
        self.mock_ydl({'duration': 42}, writes_file=False)
        self.assert_no_video()

    def test_empty_carousel(self):
        self.mock_ydl({'entries': []}, writes_file=False)
        self.assert_no_video()

    def test_download_error_is_logged(self):
        self.mock_ydl(error=yt_dlp.utils.DownloadError('Private video'))
        self.assertIn('Private video', self.assert_no_video())

    def test_rejects_other_sites(self):
        ydl = self.mock_ydl({'duration': 42})
        self.assert_no_video('https://www.youtube.com/watch?v=1')
        ydl.assert_not_called()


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
        failing = mock.AsyncMock(return_value='')
        with mock.patch('tasks.save_caption.fetch_caption', failing), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption') as parse:
            _save_caption(self.recipe.pk, self.recipe.url)
        parse.assert_not_called()
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, '')

    @override_settings(GROQ_API_KEY='test-key')
    def test_parses_the_caption(self):
        parsed = ParsedRecipe(
            ingredients=[{'name': 'beef mince', 'amount': 500, 'amount_max': None, 'unit': 'g', 'part': ''}],
            steps=[{'text': 'Brown the beef.', 'part': ''}],
            servings=4,
        )
        with mock.patch('tasks.save_caption.fetch_caption', mock.AsyncMock(return_value='Beef tacos')), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption', return_value=parsed) as parse:
            _save_caption(self.recipe.pk, self.recipe.url)
        parse.assert_called_once_with('Beef tacos')
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, 'Beef tacos')
        self.assertEqual(self.recipe.ingredients, parsed.ingredients)
        self.assertEqual(self.recipe.steps, parsed.steps)
        self.assertEqual(self.recipe.servings, 4)

    @override_settings(GROQ_API_KEY='test-key')
    def test_fills_in_only_what_the_cook_left_out(self):
        self.recipe.name, self.recipe.tag, self.recipe.minutes, self.recipe.difficulty = 'My tacos', '', None, ''
        self.recipe.save()
        parsed = ParsedRecipe(name='Beef tacos', tag='Beef', minutes=25, difficulty='medium')
        with mock.patch('tasks.save_caption.fetch_caption', mock.AsyncMock(return_value='Beef tacos')), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption', return_value=parsed):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(
            (self.recipe.name, self.recipe.tag, self.recipe.minutes, self.recipe.difficulty),
            ('My tacos', 'Beef', 25, 'medium'),
        )

    def test_parse_failure_keeps_the_caption(self):
        with mock.patch('tasks.save_caption.fetch_caption', mock.AsyncMock(return_value='Beef tacos')), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption', return_value=None):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, 'Beef tacos')
        self.assertEqual(self.recipe.ingredients, [])


@override_settings(AI_PROVIDER='groq', GROQ_API_KEY='test-key', GROQ_MODEL='test-model')
class ParseCaptionTests(SimpleTestCase):
    """parse_caption with the Groq client mocked out, so no network is needed."""

    def mock_groq(self, content=None, error=None):
        client = mock.MagicMock()
        create = client.chat.completions.create
        if error:
            create.side_effect = error
        else:
            create.return_value.choices = [mock.Mock(message=mock.Mock(content=content))]
        patcher = mock.patch('ai_providers.groq_provider.Groq', return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return create

    def test_asks_for_the_recipe_schema(self):
        create = self.mock_groq(json.dumps({
            'name': ' Crispy rice salad ',
            'tag': 'Rice',
            'minutes': 25,
            'difficulty': 'easy',
            'ingredients': [{'name': ' rice ', 'amount': 2, 'unit': 'cups'}],
            'steps': [{'text': 'Cook the rice.', 'part': ''}],
            'servings': 2,
        }))
        parsed = parse_caption('Crispy rice salad: 2 cups rice...')
        self.assertEqual(
            (parsed.name, parsed.tag, parsed.minutes, parsed.difficulty),
            ('Crispy rice salad', 'Rice', 25, 'easy'),
        )
        self.assertEqual(parsed.ingredients, [{'name': 'rice', 'amount': 2, 'amount_max': None, 'unit': 'cups', 'part': ''}])
        self.assertEqual(parsed.steps, [{'text': 'Cook the rice.', 'part': ''}])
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
            'steps': [{'text': 'Whisk.', 'part': ''}, {'text': '  ', 'part': ''}],
            'servings': 0,
            'minutes': -10,
            'difficulty': 'impossible',
            'name': 'x' * 200,
        }))
        parsed = parse_caption('Eggs')
        self.assertEqual(parsed.ingredients, [
            {'name': 'salt', 'amount': None, 'amount_max': None, 'unit': '', 'part': ''},
            {'name': 'eggs', 'amount': None, 'amount_max': None, 'unit': '', 'part': ''},
        ])
        self.assertEqual(parsed.steps, [{'text': 'Whisk.', 'part': ''}])
        self.assertIsNone(parsed.servings)
        self.assertIsNone(parsed.minutes)
        self.assertEqual(parsed.difficulty, '')
        self.assertEqual(parsed.tag, '')
        self.assertEqual(len(parsed.name), 120)

    def test_keeps_a_range_of_amounts(self):
        self.mock_groq(json.dumps({
            'ingredients': [
                {'name': 'olive oil', 'amount': 2, 'amount_max': 3, 'unit': 'tbsp'},
                {'name': 'garlic', 'amount': 3, 'amount_max': 2, 'unit': 'clove'},
                {'name': 'chilli', 'amount': None, 'amount_max': 1, 'unit': ''},
            ],
        }))
        parsed = parse_caption('2-3 tbsp olive oil')
        self.assertEqual(parsed.ingredients, [
            {'name': 'olive oil', 'amount': 2, 'amount_max': 3, 'unit': 'tbsp', 'part': ''},
            {'name': 'garlic', 'amount': 3, 'amount_max': None, 'unit': 'clove', 'part': ''},
            {'name': 'chilli', 'amount': None, 'amount_max': None, 'unit': '', 'part': ''},
        ])

    def test_keeps_the_captions_parts(self):
        self.mock_groq(json.dumps({
            'ingredients': [
                {'name': 'soy sauce', 'amount': 2, 'amount_max': None, 'unit': 'tbsp', 'part': ' Sauce: '},
                {'name': 'chicken thighs', 'amount': 500, 'amount_max': None, 'unit': 'g', 'part': 'Chicken'},
                {'name': 'rice', 'amount': 1, 'amount_max': None, 'unit': 'cup', 'part': 'x' * 60},
            ],
            'steps': [
                {'text': 'Mix the sauce.', 'part': 'Sauce'},
                {'text': 'Fry the chicken.', 'part': 'Chicken'},
                {'text': 'Serve.', 'part': ''},
            ],
        }))
        parsed = parse_caption('For the sauce: ... For the chicken: ...')
        self.assertEqual([i['part'] for i in parsed.ingredients], ['Sauce', 'Chicken', 'x' * 40])
        self.assertEqual(parsed.steps, [
            {'text': 'Mix the sauce.', 'part': 'Sauce'},
            {'text': 'Fry the chicken.', 'part': 'Chicken'},
            {'text': 'Serve.', 'part': ''},
        ])

    def test_accepts_plain_string_steps(self):
        self.mock_groq(json.dumps({'steps': [' Whisk. ', '']}))
        self.assertEqual(parse_caption('Eggs').steps, [{'text': 'Whisk.', 'part': ''}])

    def test_empty_caption_skips_groq(self):
        create = self.mock_groq('{}')
        self.assertEqual(parse_caption('  '), ParsedRecipe())
        create.assert_not_called()

    @override_settings(GROQ_API_KEY='')
    def test_skips_groq_without_a_key(self):
        create = self.mock_groq('{}')
        self.assertIsNone(parse_caption('Tacos'))
        create.assert_not_called()

    def test_groq_error_is_logged(self):
        self.mock_groq(error=groq.APIConnectionError(request=mock.Mock()))
        with self.assertLogs('tasks.recipe_parser', 'WARNING'):
            self.assertIsNone(parse_caption('Tacos'))

    def test_invalid_json_is_logged(self):
        self.mock_groq('not json')
        with self.assertLogs('tasks.recipe_parser', 'WARNING') as logs:
            self.assertIsNone(parse_caption('Tacos'))
        self.assertIn('invalid JSON', logs.output[0])


class GetProviderTests(SimpleTestCase):
    @override_settings(AI_PROVIDER='Groq')
    def test_returns_the_configured_provider(self):
        self.assertIsInstance(get_provider(), GroqProvider)

    def test_unknown_provider_raises(self):
        with self.assertRaisesMessage(ValueError, 'Unknown AI provider'):
            get_provider('nope')

