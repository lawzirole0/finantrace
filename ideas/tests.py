import requests
from unittest.mock import patch
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Idea, UserIdea
from .services.ai_generator import _fallback_ideas, _parse_response
from .services.google_search import search_business_ideas, _fallback_search_results
from .services.live_data import get_scaling_insights, get_live_stats, _fallback_scaling_results, _fallback_stats_results
from .services.free_search import fetch_free_results, parse_free_results


class IdeaModelTest(TestCase):
    def setUp(self):
        self.idea = Idea.objects.create(
            title="Test SaaS",
            description="A test business idea",
            industry="fintech",
            market_demand=85,
            ease_of_entry="easy",
            risk_level="low",
            profit_range_min=10000,
            profit_range_max=50000,
        )

    def test_idea_creation(self):
        self.assertEqual(str(self.idea), "Test SaaS")
        self.assertTrue(self.idea.is_active)

    def test_idea_defaults(self):
        self.assertEqual(self.idea.monthly_revenue_min, 0)
        self.assertEqual(self.idea.time_to_revenue, 3)
        self.assertEqual(self.idea.growth_potential, 50)


class IdeasViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.user.profile.subscription_status = 'growing'
        self.user.profile.save(update_fields=['subscription_status'])
        self.client.login(username='testuser', password='pass123')
        self.idea = Idea.objects.create(
            title="FinTech App", description="A fintech idea",
            industry="fintech", market_demand=90, ease_of_entry="medium",
            risk_level="medium", profit_range_min=20000, profit_range_max=100000,
            steps_to_start="Step 1\nStep 2\nStep 3",
            key_metrics="Metric 1\nMetric 2",
        )

    def test_idea_feed_get(self):
        response = self.client.get(reverse('ideas'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'ideas/feed.html')
        self.assertContains(response, 'FinTech App')

    @patch('ideas.views.get_personalized_ideas', return_value=_fallback_ideas('freelancer'))
    def test_idea_feed_post_ai(self, mock_ai):
        response = self.client.post(reverse('ideas'), {'get_ai_suggestions': '1', 'interests': 'AI, SaaS'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('ai_ideas', response.context)
        self.assertEqual(len(response.context['ai_ideas']), 3)
        mock_ai.assert_called_once()

    @patch('ideas.views.search_business_ideas', return_value=_fallback_search_results('freelancer'))
    def test_idea_feed_post_google_search(self, mock_search):
        response = self.client.post(reverse('ideas'), {'search_google': '1', 'google_query': 'tech startups'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('google_results', response.context)
        self.assertEqual(len(response.context['google_results']), 6)
        mock_search.assert_called_once()

    @patch('ideas.views.get_scaling_insights', return_value=[
        {'title': 'Scaling Guide', 'snippet': 'snippet', 'link': 'http://example.com', 'source': 'example.com'}
    ])
    def test_idea_detail(self, mock_scaling):
        response = self.client.get(reverse('idea_detail', args=[self.idea.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'ideas/detail.html')
        self.assertContains(response, 'FinTech App')
        self.assertIn('match_score', response.context)
        self.assertIn('scaling_insights', response.context)
        mock_scaling.assert_called_once()

    @patch('ideas.views.get_scaling_insights', return_value=_fallback_scaling_results('Bakery', 'food'))
    def test_idea_detail_free_user_gets_limited_insights(self, mock_scaling):
        self.user.profile.subscription_status = 'free'
        self.user.profile.save(update_fields=['subscription_status'])
        response = self.client.get(reverse('idea_detail', args=[self.idea.id]))
        self.assertEqual(len(response.context['scaling_insights']), 3)

    @patch('ideas.views.get_live_stats', return_value=_fallback_stats_results('bakery revenue'))
    def test_idea_detail_post_fetch_stats(self, mock_stats):
        response = self.client.post(reverse('idea_detail', args=[self.idea.id]), {'fetch_stats': '1', 'stats_query': 'bakery revenue'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('stats_results', response.context)
        self.assertEqual(len(response.context['stats_results']), 6)
        self.assertEqual(response.context['stats_query'], 'bakery revenue')
        mock_stats.assert_called_once_with('bakery revenue')

    @patch('ideas.views.get_live_stats', return_value=_fallback_stats_results('profit margin'))
    def test_idea_detail_get_stats_param(self, mock_stats):
        response = self.client.get(reverse('idea_detail', args=[self.idea.id]) + '?stats=profit+margin')
        self.assertEqual(response.status_code, 200)
        self.assertIn('stats_results', response.context)
        mock_stats.assert_called_once_with('profit margin')

    @patch('ideas.views.get_live_stats', return_value=_fallback_stats_results('bakery revenue'))
    def test_notepad_detail_fetch_stats(self, mock_stats):
        user_idea = UserIdea.objects.create(user=self.user, title='My Bakery', description='Bakery plan')
        response = self.client.post(reverse('idea_notepad_detail', args=[user_idea.id]), {'action': 'fetch_stats', 'stats_query': 'bakery revenue'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('stats_results', response.context)
        self.assertEqual(len(response.context['stats_results']), 6)
        mock_stats.assert_called_once_with('bakery revenue')

    @patch('ideas.views.get_scaling_insights', return_value=_fallback_scaling_results('Bakery', 'food'))
    def test_notepad_detail(self, mock_scaling):
        user_idea = UserIdea.objects.create(user=self.user, title='My Bakery', description='Bakery plan')
        response = self.client.get(reverse('idea_notepad_detail', args=[user_idea.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'ideas/notepad_detail.html')
        self.assertContains(response, 'My Bakery')
        self.assertIn('scaling_insights', response.context)
        mock_scaling.assert_called_once()

    def test_idea_detail_steps_parsed(self):
        response = self.client.get(reverse('idea_detail', args=[self.idea.id]))
        self.assertEqual(len(response.context['steps']), 3)
        self.assertEqual(len(response.context['metrics']), 2)

    def test_idea_detail_404(self):
        response = self.client.get(reverse('idea_detail', args=[9999]))
        self.assertEqual(response.status_code, 404)


class AIGeneratorFallbackTest(TestCase):
    def test_fallback_returns_three_ideas(self):
        ideas = _fallback_ideas("freelancer")
        self.assertEqual(len(ideas), 3)

    def test_fallback_contains_required_fields(self):
        ideas = _fallback_ideas("creator")
        required = {'title', 'description', 'market_demand', 'ease', 'profit_range',
                     'startup_cost', 'time_to_revenue', 'time_to_profit', 'growth_potential', 'risk'}
        for idea in ideas:
            self.assertTrue(required.issubset(idea.keys()), f"Missing fields in {idea['title']}")

    def test_fallback_interpolates_profession(self):
        ideas = _fallback_ideas("retail")
        for idea in ideas:
            self.assertIn('retail', idea['title'].lower() or idea['description'].lower())

    def test_parse_response_valid_json(self):
        text = '[{"title": "Test Idea", "description": "Desc", "market_demand": 80}]'
        result = _parse_response(text)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['title'], 'Test Idea')

    def test_parse_response_invalid_falls_back(self):
        result = _parse_response("not json at all")
        self.assertEqual(len(result), 3)


class GoogleSearchTest(TestCase):
    def test_fallback_returns_six_results(self):
        results = _fallback_search_results('freelancer')
        self.assertEqual(len(results), 6)

    def test_fallback_contains_required_fields(self):
        results = _fallback_search_results('creator')
        required = {'title', 'snippet', 'link', 'source'}
        for r in results:
            self.assertTrue(required.issubset(r.keys()), f'Missing fields in {r["title"]}')

    def test_fallback_interpolates_profession(self):
        results = _fallback_search_results('retail')
        found = any('retail' in r['title'].lower() or 'retail' in r['snippet'].lower() for r in results)
        self.assertTrue(found)

    @patch('ideas.services.google_search.get_cse_api_key', return_value='')
    @patch('ideas.services.google_search.fetch_free_results', return_value=[])
    def test_search_falls_back_without_key(self, mock_free, mock_key):
        results = search_business_ideas('freelancer')
        self.assertEqual(len(results), 6)

    @patch('ideas.services.google_search.get_cse_api_key', return_value='fake_key')
    @patch('ideas.services.google_search.get_cse_cx', return_value='fake_cx')
    @patch('ideas.services.google_search.fetch_free_results', return_value=[])
    def test_search_falls_back_on_request_error(self, mock_free, mock_cx, mock_key):
        results = search_business_ideas('freelancer')
        self.assertEqual(len(results), 6)


class ScalingInsightsTest(TestCase):
    def test_fallback_returns_six_results(self):
        results = _fallback_scaling_results('Bakery', 'food')
        self.assertEqual(len(results), 6)

    def test_fallback_contains_required_fields(self):
        results = _fallback_scaling_results('SaaS', 'fintech')
        required = {'title', 'snippet', 'link', 'source'}
        for r in results:
            self.assertTrue(required.issubset(r.keys()), f'Missing fields in {r["title"]}')

    def test_fallback_interpolates_title(self):
        results = _fallback_scaling_results('Bakery', 'food')
        found = any('Bakery' in r['title'] for r in results)
        self.assertTrue(found)

    def test_limit_is_respected(self):
        results = get_scaling_insights('Unique Limit', 'food', limit=3)
        self.assertEqual(len(results), 3)

    @patch('ideas.services.live_data.get_cse_api_key', return_value='')
    @patch('ideas.services.live_data.fetch_free_results', return_value=[])
    def test_falls_back_without_key(self, mock_free, mock_key):
        results = get_scaling_insights('No Key Check', 'food')
        self.assertEqual(len(results), 6)

    @patch('ideas.services.live_data.get_cse_api_key', return_value='fake_key')
    @patch('ideas.services.live_data.get_cse_cx', return_value='fake_cx')
    @patch('ideas.services.live_data.fetch_free_results', return_value=[])
    def test_falls_back_on_request_error(self, mock_free, mock_cx, mock_key):
        results = get_scaling_insights('Request Error Check', 'food')
        self.assertEqual(len(results), 6)

    def test_cache_returns_cached_results(self):
        with patch('ideas.services.live_data._fetch_scaling_results', return_value=_fallback_scaling_results('Cache Check', 'food')) as mock_fetch:
            get_scaling_insights('Cache Check', 'food')
            get_scaling_insights('Cache Check', 'food')
            mock_fetch.assert_called_once()


class LiveStatsTest(TestCase):
    def test_empty_query_returns_empty(self):
        self.assertEqual(get_live_stats(''), [])

    def test_fallback_returns_six_results(self):
        results = get_live_stats('bakery revenue Nigeria')
        self.assertEqual(len(results), 6)

    def test_fallback_contains_required_fields(self):
        results = get_live_stats('solar energy cost')
        required = {'title', 'snippet', 'link', 'source', 'has_stats'}
        for r in results:
            self.assertTrue(required.issubset(r.keys()), f'Missing fields in {r["title"]}')

    def test_fallback_flags_has_stats(self):
        results = get_live_stats('bakery profit')
        self.assertTrue(any(r['has_stats'] for r in results))

    def test_contains_stats_detects_figures(self):
        from ideas.services.free_search import contains_stats
        self.assertTrue(contains_stats('Average revenue ₦500,000 per month'))
        self.assertFalse(contains_stats('A guide to growing a bakery business'))

    def test_limit_is_respected(self):
        results = get_live_stats('Unique Stats Limit', limit=3)
        self.assertEqual(len(results), 3)

    @patch('ideas.services.live_data.get_cse_api_key', return_value='')
    @patch('ideas.services.live_data.fetch_free_results', return_value=[])
    def test_falls_back_without_key(self, mock_free, mock_key):
        results = get_live_stats('coffee shop profit margin')
        self.assertEqual(len(results), 6)

    @patch('ideas.services.live_data.get_cse_api_key', return_value='fake_key')
    @patch('ideas.services.live_data.get_cse_cx', return_value='fake_cx')
    @patch('ideas.services.live_data.fetch_free_results', return_value=[])
    def test_falls_back_on_request_error(self, mock_free, mock_cx, mock_key):
        results = get_live_stats('coffee shop profit margin')
        self.assertEqual(len(results), 6)

    def test_cache_returns_cached_results(self):
        with patch('ideas.services.live_data._fetch_stats_results', return_value=_fallback_stats_results('cache')) as mock_fetch:
            get_live_stats('Cache Stats')
            get_live_stats('Cache Stats')
            mock_fetch.assert_called_once()


class FreeSearchTest(TestCase):
    MD_FIXTURE = (
        'Title: bakery revenue Nigeria at DuckDuckGo\n\n'
        'URL Source: https://html.duckduckgo.com/html/?q=bakery+revenue+Nigeria\n\n'
        'Markdown Content:\n'
        '[](https://html.duckduckgo.com/html/?q=bakery+revenue+Nigeria)\n\n'
        '## [Nigeria Bakery Products Market (2025-2031) | Size & Revenue]'
        '(https://duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.6wresearch.com%2Findustry%2Dreport%2Fnigeria%2Dbakery%2Dproducts%2Dmarket&rut=1)\n\n'
        '[![Image 1](https://external-content.duckduckgo.com/ip3/www.6wresearch.com.ico)]'
        '(https://duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.6wresearch.com%2Findustry%2Dreport%2Fnigeria%2Dbakery%2Dproducts%2Dmarket&rut=1)'
        '[www.6wresearch.com/industry-report/nigeria-bakery-products-market]'
        '(https://duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.6wresearch.com%2Findustry%2Dreport%2Fnigeria%2Dbakery%2Dproducts%2Dmarket&rut=1)\n\n'
        '[6Wresearch monitors the **Nigeria** **Bakery** market, market valued at USD 1.2 billion, with revenue analysis and growth drivers.]'
        '(https://duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.6wresearch.com%2Findustry%2Dreport%2Fnigeria%2Dbakery%2Dproducts%2Dmarket&rut=1)\n\n'
        '## [Bread Prices in Nigeria 2026]'
        '(https://duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fbread&rut=2)\n\n'
        '[Average bread price rose 15% this year according to market watchers.]'
        '(https://duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fbread&rut=2)\n\n'
    )

    def test_parse_markdown_results(self):
        results = parse_free_results(self.MD_FIXTURE)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]['title'], 'Nigeria Bakery Products Market (2025-2031) | Size & Revenue')
        self.assertEqual(results[0]['link'], 'https://www.6wresearch.com/industry-report/nigeria-bakery-products-market')
        self.assertEqual(results[0]['source'], 'www.6wresearch.com')
        self.assertIn('monitors the Nigeria Bakery market', results[0]['snippet'])
        self.assertTrue(results[0]['has_stats'])
        self.assertEqual(results[1]['link'], 'https://example.com/bread')
        self.assertIn('15%', results[1]['snippet'])
        self.assertTrue(results[1]['has_stats'])

    def test_parse_requires_required_fields(self):
        results = parse_free_results(self.MD_FIXTURE)
        required = {'title', 'snippet', 'link', 'source', 'has_stats'}
        for r in results:
            self.assertTrue(required.issubset(r.keys()))

    def test_parse_empty_markdown(self):
        self.assertEqual(parse_free_results(''), [])

    def test_parse_respects_num(self):
        self.assertEqual(len(parse_free_results(self.MD_FIXTURE, num=1)), 1)

    @patch('ideas.services.free_search.requests.get', side_effect=requests.RequestException)
    def test_returns_empty_on_error(self, mock_get):
        self.assertEqual(fetch_free_results('bakery'), [])

    @patch('ideas.services.free_search.requests.get')
    def test_direct_ddg_html_path(self, mock_get):
        class Resp:
            text = (
                '<html><div class="result">'
                '<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Ffoo&rut=1">'
                'Example &amp; Co Stats</a>'
                '<a class="result__snippet" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Ffoo&rut=1">'
                'Revenue grew 25% last year</a>'
                '</div></html>'
            )
            def raise_for_status(self):
                return None
        mock_get.return_value = Resp()
        results = fetch_free_results('bakery')
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['title'], 'Example & Co Stats')
        self.assertEqual(results[0]['link'], 'https://example.com/foo')
        self.assertEqual(results[0]['source'], 'example.com')
        self.assertTrue(results[0]['has_stats'])
