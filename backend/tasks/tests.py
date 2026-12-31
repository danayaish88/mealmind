import json
from pathlib import Path
from unittest import mock

import groq
import yt_dlp
from django.test import SimpleTestCase, TestCase, override_settings

from google.genai import types

from ai_providers import GeminiProvider, GroqProvider, ProviderError, get_provider
from api.models import Recipe

from .fetch_post import MAX_DURATION, Video, fetched_post
from .recipe_parser import RECIPE_SCHEMA, ParsedRecipe, can_parse_video, parse_caption, parse_video
from .save_caption import _save_caption


class FetchedPostTests(SimpleTestCase):
    """fetched_post with yt-dlp mocked out: the fake download writes a small file."""

    url = 'https://www.tiktok.com/@cook/video/123'
    video_info = {'description': 'Tacos', 'duration': 42, 'formats': [{'vcodec': 'h264'}]}

    def mock_ydl(self, info=None, error=None, download_error=None, writes_file=True):
        ydl = mock.MagicMock()
        ydl.__enter__.return_value = ydl
        ydl.extract_info.side_effect = error
        ydl.extract_info.return_value = info
        ydl.sanitize_info.side_effect = lambda info, remove_private_keys: dict(info)

        def build(options):
            def process_ie_result(info, download):
                if download_error:
                    raise download_error
                path = Path(options['paths']['home']) / 'video.mp4'
                if writes_file:
                    path.write_bytes(b'video')
                return {**info, 'requested_downloads': [{'filepath': str(path)}]}

            ydl.process_ie_result.side_effect = process_ie_result
            return ydl

        patcher = mock.patch('tasks.fetch_post.yt_dlp.YoutubeDL', side_effect=build)
        patcher.start()
        self.addCleanup(patcher.stop)
        return ydl

    def assert_no_video(self):
        """The video can't be had, but the caption is still there. Returns the log."""
        with fetched_post(self.url) as post:
            with self.assertLogs('tasks.fetch_post', 'WARNING') as logs:
                self.assertIsNone(post.download_video())
            self.assertEqual(post.caption, 'Tacos')
        return logs.output[0]

    def test_reads_the_caption_without_downloading(self):
        ydl = self.mock_ydl({'description': '  Crispy rice salad  ', 'title': 'Video'})
        with fetched_post(self.url) as post:
            self.assertEqual(post.caption, 'Crispy rice salad')
        ydl.extract_info.assert_called_once_with(self.url, download=False)
        ydl.process_ie_result.assert_not_called()

    def test_caption_falls_back_to_title(self):
        self.mock_ydl({'description': None, 'title': 'Lemon pasta'})
        with fetched_post('https://www.instagram.com/reel/abc/') as post:
            self.assertEqual(post.caption, 'Lemon pasta')

    def test_rejects_other_sites(self):
        ydl = self.mock_ydl(self.video_info)
        for url in [
            'https://www.youtube.com/watch?v=1',
            'https://notinstagram.com/reel/abc/',
            'https://instagram.com.evil.example/reel/abc/',
            'file:///etc/passwd',
        ]:
            with self.subTest(url=url), self.assertLogs('tasks.fetch_post', 'WARNING'):
                with fetched_post(url) as post:
                    self.assertIsNone(post)
        ydl.extract_info.assert_not_called()

    def test_lookup_error_is_logged(self):
        self.mock_ydl(error=yt_dlp.utils.DownloadError('Private video'))
        with self.assertLogs('tasks.fetch_post', 'WARNING') as logs:
            with fetched_post('https://vm.tiktok.com/ZMabc/') as post:
                self.assertIsNone(post)
        self.assertIn('Private video', logs.output[0])

    def test_downloads_the_video_with_one_lookup(self):
        ydl = self.mock_ydl(self.video_info)
        with fetched_post(self.url) as post:
            video = post.download_video()
            self.assertEqual(video.path.read_bytes(), b'video')
            self.assertEqual(video.duration, 42)
        self.assertFalse(video.path.parent.exists())
        ydl.extract_info.assert_called_once()

    def test_deletes_the_video_after_an_error(self):
        self.mock_ydl(self.video_info)
        with self.assertRaisesMessage(RuntimeError, 'boom'):
            with fetched_post(self.url) as post:
                video = post.download_video()
                raise RuntimeError('boom')
        self.assertFalse(video.path.parent.exists())

    def test_downloads_the_first_video_of_a_carousel(self):
        self.mock_ydl({'description': 'Tacos', 'entries': [self.video_info]})
        with fetched_post(self.url) as post:
            self.assertEqual(post.download_video().duration, 42)

    def test_download_error_keeps_the_caption(self):
        self.mock_ydl(self.video_info, download_error=yt_dlp.utils.DownloadError('HTTP 403'))
        self.assertIn('HTTP 403', self.assert_no_video())

    def test_skips_long_videos(self):
        ydl = self.mock_ydl({**self.video_info, 'duration': MAX_DURATION + 1})
        self.assert_no_video()
        ydl.process_ie_result.assert_not_called()

    def test_skipped_download_gives_no_video(self):
        self.mock_ydl(self.video_info, writes_file=False)
        self.assert_no_video()

    def test_posts_without_a_video(self):
        for extra in [{'formats': []}, {'formats': [{'vcodec': 'none'}]}, {'entries': []}]:
            with self.subTest(extra=extra):
                ydl = self.mock_ydl({**self.video_info, **extra})
                self.assert_no_video()
                ydl.process_ie_result.assert_not_called()


def fake_post(caption):
    """Stands in for fetched_post; caption None means the post can't be read."""
    fetched = mock.MagicMock()
    fetched.return_value.__enter__.return_value = None if caption is None else mock.Mock(caption=caption)
    fetched.return_value.__exit__.return_value = False
    return mock.patch('tasks.save_caption.fetched_post', fetched)


@override_settings(GROQ_API_KEY='', GEMINI_API_KEY='')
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
        with fake_post('Beef tacos'):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, 'Beef tacos')

    def test_failure_leaves_caption_empty(self):
        with fake_post(None), \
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
        with fake_post('Beef tacos'), \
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
        with fake_post('Beef tacos'), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption', return_value=parsed):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(
            (self.recipe.name, self.recipe.tag, self.recipe.minutes, self.recipe.difficulty),
            ('My tacos', 'Beef', 25, 'medium'),
        )

    def test_parse_failure_keeps_the_caption(self):
        with fake_post('Beef tacos'), \
                mock.patch('tasks.save_caption.recipe_parser.parse_caption', return_value=None):
            _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.caption, 'Beef tacos')
        self.assertEqual(self.recipe.ingredients, [])


@override_settings(GROQ_API_KEY='test-key', GEMINI_API_KEY='test-key', VIDEO_AI_PROVIDER='gemini')
class SaveVideoTests(TestCase):
    """The background task when it can use the video."""

    from_video = ParsedRecipe(name='Garlic rice', steps=[{'text': 'Fry the garlic.', 'part': ''}])
    from_caption = ParsedRecipe(name='Rice')

    def setUp(self):
        self.recipe = Recipe.objects.create(url='https://www.tiktok.com/@cook/video/123')
        self.video = Video(path=Path('video.mp4'), duration=60)
        self.post = mock.Mock(caption='So good!', url=self.recipe.url)
        self.post.download_video.return_value = self.video
        fetched = self.patch('fetched_post')
        fetched.return_value.__enter__.return_value = self.post
        fetched.return_value.__exit__.return_value = False
        self.exit = fetched.return_value.__exit__
        self.patch('connection')
        self.parse_video = self.patch('recipe_parser.parse_video', return_value=self.from_video)
        self.parse_caption = self.patch('recipe_parser.parse_caption', return_value=self.from_caption)

    def patch(self, target, **kwargs):
        patcher = mock.patch(f'tasks.save_caption.{target}', new_callable=mock.MagicMock, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def run_task(self):
        _save_caption(self.recipe.pk, self.recipe.url)
        self.recipe.refresh_from_db()

    def test_uses_the_video_while_it_still_exists(self):
        self.parse_video.side_effect = lambda *args: self.exit.assert_not_called() or self.from_video
        self.run_task()
        self.parse_video.assert_called_once_with(self.video, 'So good!')
        self.parse_caption.assert_not_called()
        self.assertEqual(self.recipe.name, 'Garlic rice')
        self.assertEqual(self.recipe.steps, self.from_video.steps)
        self.assertEqual(self.recipe.caption, 'So good!')

    def test_works_without_a_caption(self):
        self.post.caption = ''
        self.run_task()
        self.assertEqual(self.recipe.name, 'Garlic rice')

    def test_keeps_the_cooks_name(self):
        Recipe.objects.filter(pk=self.recipe.pk).update(name='My rice')
        self.run_task()
        self.assertEqual(self.recipe.name, 'My rice')

    def test_falls_back_to_the_caption_without_a_video(self):
        self.post.download_video.return_value = None
        self.run_task()
        self.parse_video.assert_not_called()
        self.assertEqual(self.recipe.name, 'Rice')

    def test_falls_back_to_the_caption_when_parsing_fails(self):
        self.parse_video.return_value = None
        self.run_task()
        self.parse_caption.assert_called_once_with('So good!')
        self.assertEqual(self.recipe.name, 'Rice')

    def test_falls_back_to_the_caption_after_an_unexpected_error(self):
        self.post.download_video.side_effect = RuntimeError('boom')
        with self.assertLogs('tasks.save_caption', 'ERROR'):
            self.run_task()
        self.assertEqual(self.recipe.name, 'Rice')

    @override_settings(GEMINI_API_KEY='')
    def test_downloads_nothing_without_a_key(self):
        self.run_task()
        self.post.download_video.assert_not_called()
        self.assertEqual(self.recipe.name, 'Rice')

    def test_no_video_and_no_caption(self):
        self.post.caption = ''
        self.post.download_video.return_value = None
        self.run_task()
        self.parse_caption.assert_not_called()
        self.assertEqual((self.recipe.name, self.recipe.steps), ('', []))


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


@override_settings(VIDEO_AI_PROVIDER='gemini', GEMINI_API_KEY='test-key')
class ParseVideoTests(SimpleTestCase):
    """parse_video with the provider's video call mocked out."""

    video = Video(path=Path('video.mp4'), duration=60)

    def mock_provider(self, data=None, error=None):
        patcher = mock.patch.object(
            GeminiProvider, 'complete_json_from_video', return_value=data, side_effect=error
        )
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_sends_the_video_and_the_caption(self):
        ask = self.mock_provider({
            'name': ' Garlic rice ',
            'ingredients': [{'name': 'garlic', 'amount': 2, 'amount_max': None, 'unit': 'clove', 'part': ''}],
            'steps': [{'text': 'Fry the garlic.', 'part': ''}, {'text': ' ', 'part': ''}],
        })
        parsed = parse_video(self.video, ' So good! ')
        self.assertEqual(parsed.name, 'Garlic rice')
        self.assertEqual(parsed.ingredients[0]['amount'], 2)
        self.assertEqual(parsed.steps, [{'text': 'Fry the garlic.', 'part': ''}])
        _, message, path, _, schema, _ = ask.call_args.args
        self.assertEqual(message, 'The caption:\n\nSo good!')
        self.assertEqual(path, self.video.path)
        self.assertEqual(schema, RECIPE_SCHEMA)

    def test_works_without_a_caption(self):
        ask = self.mock_provider({'name': 'Garlic rice'})
        self.assertEqual(parse_video(self.video, '  ').name, 'Garlic rice')
        self.assertEqual(ask.call_args.args[1], 'This post has no caption.')

    def test_looks_at_fewer_frames_in_long_videos(self):
        ask = self.mock_provider({})
        for duration, fps in [(120, 2), (121, 1), (None, 1)]:
            with self.subTest(duration=duration):
                parse_video(Video(path=Path('video.mp4'), duration=duration), '')
                self.assertEqual(ask.call_args.args[3], fps)

    def test_failures_are_logged(self):
        for data, error in [(None, ProviderError('quota')), (['not a recipe'], None)]:
            with self.subTest(data=data, error=error):
                self.mock_provider(data, error)
                with self.assertLogs('tasks.recipe_parser', 'WARNING'):
                    self.assertIsNone(parse_video(self.video, 'Tacos'))

    def test_skips_the_provider_without_a_key(self):
        ask = self.mock_provider({})
        self.assertTrue(can_parse_video())
        with override_settings(GEMINI_API_KEY=''):
            self.assertFalse(can_parse_video())
            self.assertIsNone(parse_video(self.video, 'Tacos'))
        ask.assert_not_called()


@override_settings(GEMINI_API_KEY='test-key', GEMINI_MODEL='test-model')
class GeminiProviderTests(SimpleTestCase):
    """GeminiProvider with the Gemini client mocked out, so no network is needed."""

    schema = {'type': 'object'}

    def setUp(self):
        self.client = mock.MagicMock()
        self.client.__enter__.return_value = self.client
        self.client.__exit__.return_value = False
        self.client.files.upload.return_value = self.file('ACTIVE')
        self.create = self.client.interactions.create
        self.reply('{"name": "Tacos"}')
        for target, value in [('genai.Client', self.client), ('time.sleep', None)]:
            patcher = mock.patch(f'ai_providers.gemini_provider.{target}', return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def file(self, state):
        return types.File(name='files/abc', uri='https://files/abc', mime_type='video/mp4', state=state)

    def reply(self, text, status='completed'):
        self.create.return_value = mock.Mock(status=status, output_text=text)

    def ask_about_video(self):
        return GeminiProvider().complete_json_from_video(
            'Be a cook.', 'The caption', Path('video.mp4'), 2, self.schema, 'recipe'
        )

    def assert_deleted(self):
        self.client.files.delete.assert_called_once_with(name='files/abc')

    def test_asks_about_text(self):
        data = GeminiProvider().complete_json('Be a cook.', 'The caption', self.schema, 'recipe')
        self.assertEqual(data, {'name': 'Tacos'})
        kwargs = self.create.call_args.kwargs
        self.assertEqual(kwargs['model'], 'test-model')
        self.assertEqual(kwargs['system_instruction'], 'Be a cook.')
        self.assertEqual(kwargs['input'], [{'type': 'text', 'text': 'The caption'}])
        self.assertEqual(kwargs['response_format']['schema'], self.schema)
        self.assertIs(kwargs['store'], False)
        self.client.files.upload.assert_not_called()

    def test_asks_about_a_video_then_deletes_it(self):
        self.assertEqual(self.ask_about_video(), {'name': 'Tacos'})
        self.client.files.upload.assert_called_once_with(file=Path('video.mp4'))
        video, text = self.create.call_args.kwargs['input']
        self.assertEqual(video['uri'], 'https://files/abc')
        self.assertEqual(video['processing'], {'type': 'static', 'fps': 2})
        self.assertEqual(text, {'type': 'text', 'text': 'The caption'})
        self.assert_deleted()

    def test_waits_until_the_video_is_ready(self):
        self.client.files.upload.return_value = self.file('PROCESSING')
        self.client.files.get.side_effect = [self.file('PROCESSING'), self.file('ACTIVE')]
        self.assertEqual(self.ask_about_video(), {'name': 'Tacos'})
        self.assertEqual(self.client.files.get.call_count, 2)

    def test_gives_up_on_a_video_that_is_never_ready(self):
        self.client.files.upload.return_value = self.file('PROCESSING')
        with mock.patch('ai_providers.gemini_provider.PROCESSING_TIMEOUT', -1):
            with self.assertRaisesMessage(ProviderError, 'took too long'):
                self.ask_about_video()
        self.create.assert_not_called()
        self.assert_deleted()

    def test_video_gemini_cannot_prepare(self):
        self.client.files.upload.return_value = self.file('FAILED')
        with self.assertRaisesMessage(ProviderError, 'could not prepare'):
            self.ask_about_video()
        self.assert_deleted()

    def test_library_error_becomes_provider_error(self):
        self.create.side_effect = RuntimeError('quota')
        with self.assertRaisesMessage(ProviderError, 'quota'):
            self.ask_about_video()
        self.assert_deleted()

    def test_failed_delete_keeps_the_reply(self):
        self.client.files.delete.side_effect = RuntimeError('offline')
        with self.assertLogs('ai_providers.gemini_provider', 'WARNING'):
            self.assertEqual(self.ask_about_video(), {'name': 'Tacos'})

    def test_unusable_replies(self):
        for text, status in [('not json', 'completed'), (None, 'completed'), ('{"name": "Ta', 'incomplete')]:
            with self.subTest(text=text, status=status):
                self.reply(text, status)
                with self.assertRaises(ProviderError):
                    GeminiProvider().complete_json('Be a cook.', 'Hi', self.schema, 'recipe')


class GetProviderTests(SimpleTestCase):
    def test_gemini_is_available(self):
        self.assertIsInstance(get_provider('gemini'), GeminiProvider)

    def test_groq_cannot_read_video(self):
        with self.assertRaisesMessage(ProviderError, 'groq cannot read video'):
            GroqProvider().complete_json_from_video('', '', Path('video.mp4'), 1, {}, 'recipe')

    @override_settings(AI_PROVIDER='Groq')
    def test_returns_the_configured_provider(self):
        self.assertIsInstance(get_provider(), GroqProvider)

    def test_unknown_provider_raises(self):
        with self.assertRaisesMessage(ValueError, 'Unknown AI provider'):
            get_provider('nope')

