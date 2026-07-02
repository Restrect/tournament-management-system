from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import Tournament, Team, Match


class TournamentModelTest(TestCase):
    def setUp(self):
        self.tournament = Tournament.objects.create(
            name='Test Tournament',
            start_date=timezone.now().date(),
            prize_pool=10000
        )

    def test_tournament_creation(self):
        self.assertEqual(self.tournament.name, 'Test Tournament')
        self.assertEqual(self.tournament.prize_pool, 10000)

    def test_tournament_status_property(self):
        self.assertIn(self.tournament.dynamic_status, ['Текущий', 'Предстоит'])

    def test_prize_pool_display(self):
        self.assertEqual(self.tournament.get_prize_pool_display(), '$10K')


class TeamModelTest(TestCase):
    def setUp(self):
        self.team = Team.objects.create(
            name='Test Team',
            country='Russia',
            city='Moscow'
        )

    def test_team_creation(self):
        self.assertEqual(self.team.name, 'Test Team')
        self.assertEqual(str(self.team), 'Test Team')


class MatchModelTest(TestCase):
    def setUp(self):
        self.tournament = Tournament.objects.create(
            name='Test Tournament',
            start_date=timezone.now().date()
        )
        self.stage = self.tournament.stages.create(
            name='Main Stage',
            stage_type='knockout',
            order_index=1
        )
        self.team1 = Team.objects.create(name='Team A')
        self.team2 = Team.objects.create(name='Team B')

        self.match = Match.objects.create(
            tournament=self.tournament,
            stage=self.stage,
            round_name='1/8 финала',
            team1=self.team1,
            team2=self.team2,
            scheduled_time=timezone.now()
        )

    def test_match_creation(self):
        self.assertEqual(self.match.status, 'scheduled')
        self.assertIsNone(self.match.winner)

    def test_update_winner(self):
        self.match.team1_score = 2
        self.match.team2_score = 1
        self.match.status = 'completed'
        winner = self.match.update_winner()
        self.assertEqual(winner, self.team1)


class TournamentViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.tournament = Tournament.objects.create(
            name='View Test Tournament',
            start_date=timezone.now().date(),
            status='active'
        )

    def test_home_page_status_code(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'main/home.html')

    def test_tournament_list_status_code(self):
        response = self.client.get(reverse('tournament-list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'View Test Tournament')

    def test_tournament_detail_status_code(self):
        response = self.client.get(reverse('tournament-detail', kwargs={'pk': self.tournament.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.tournament.name)