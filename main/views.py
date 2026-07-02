from django.views.generic import TemplateView, ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Q, Prefetch
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from .models import Tournament, Team, Player, Match, TournamentStage, Sport
from django.utils.dateparse import parse_date

class HomePageView(TemplateView):
    template_name = 'main/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Турниры'

        today = timezone.now().date()

        # Только не-черновики
        public_tournaments = Tournament.objects.exclude(status='draft')

        context['upcoming_tournaments'] = public_tournaments.filter(
            start_date__gt=today
        ).order_by('start_date')[:5]

        context['ongoing_tournaments'] = public_tournaments.filter(
            start_date__lte=today
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=today)
        ).order_by('-start_date')[:5]

        context['recent_tournaments'] = public_tournaments.filter(
            end_date__isnull=False,
            end_date__lt=today
        ).order_by('-end_date')[:5]

        context['total_teams'] = Team.objects.count()
        context['total_matches'] = Match.objects.filter(status='completed').count()

        return context


class TournamentListView(ListView):
    model = Tournament
    template_name = 'main/tournament_list.html'
    context_object_name = 'tournaments'
    paginate_by = 10

    def get_queryset(self):
        status = self.kwargs.get('status')
        today = timezone.now().date()

        # ИСПРАВЛЕНО: используем exclude вместо несуществующего __ne
        queryset = Tournament.objects.exclude(status='draft').prefetch_related('teams')

        if status == 'upcoming':
            # Начало ещё не наступило
            return queryset.filter(start_date__gt=today).order_by('start_date')
        elif status == 'ongoing':
            # Уже начался И ещё не закончился (end_date >= today или end_date = null)
            return queryset.filter(
                start_date__lte=today
            ).filter(
                Q(end_date__isnull=True) | Q(end_date__gte=today)
            ).order_by('-start_date')
        elif status == 'completed':
            # Уже закончился (end_date < today и end_date не null)
            return queryset.filter(
                end_date__isnull=False,
                end_date__lt=today
            ).order_by('-end_date')
        else:
            # Все публичные турниры (кроме черновиков)
            return queryset.order_by('-start_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        status = self.kwargs.get('status', 'all')
        context['title'] = {
            'all': 'Все турниры',
            'upcoming': 'Предстоящие турниры',
            'ongoing': 'Текущие турниры',
            'completed': 'Завершённые турниры',
        }.get(status, 'Турниры')
        return context


class TournamentDetailView(DetailView):
    model = Tournament
    template_name = 'main/tournament_detail.html'
    context_object_name = 'tournament'

    def get_queryset(self):
        return Tournament.objects.prefetch_related(
            'teams',
            'stages',
            Prefetch('matches', queryset=Match.objects.select_related('team1', 'team2', 'winner'))
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.object.name
        context['registered_teams'] = self.object.teams.select_related('team').all()
        context['stages'] = self.object.stages.all()

        today = timezone.now().date()
        context['can_register'] = (
                self.object.status == 'registration' and
                self.object.start_date > today and
                (self.object.max_teams is None or self.object.get_registered_teams_count() < self.object.max_teams)
        )

        # Матчи текущего турнира
        context['matches'] = self.object.matches.select_related('team1', 'team2').order_by('scheduled_time')

        return context


# Остальные классы без изменений (они не используют __ne)
class TeamListView(ListView):
    model = Team
    template_name = 'main/team_list.html'
    context_object_name = 'teams'
    paginate_by = 20

    def get_queryset(self):
        queryset = Team.objects.prefetch_related('players')
        search = self.request.GET.get('search')
        country = self.request.GET.get('country')

        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(short_name__icontains=search))
        if country:
            queryset = queryset.filter(country=country)

        return queryset.order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Команды'
        context['countries'] = Team.objects.exclude(country='').values_list('country', flat=True).distinct()
        context['search_query'] = self.request.GET.get('search', '')
        context['selected_country'] = self.request.GET.get('country', '')
        return context


class TeamDetailView(DetailView):
    model = Team
    template_name = 'main/team_detail.html'
    context_object_name = 'team'

    def get_queryset(self):
        return Team.objects.prefetch_related('players')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.object.name
        context['upcoming_matches'] = Match.objects.filter(
            Q(team1=self.object) | Q(team2=self.object),
            status='scheduled',
            scheduled_time__gte=timezone.now()
        ).select_related('tournament').order_by('scheduled_time')[:5]

        context['recent_matches'] = Match.objects.filter(
            Q(team1=self.object) | Q(team2=self.object),
            status='completed'
        ).select_related('tournament').order_by('-scheduled_time')[:10]

        return context


class MatchListView(ListView):
    model = Match
    template_name = 'main/match_list.html'
    context_object_name = 'matches'
    paginate_by = 25

    def get_queryset(self):
        queryset = Match.objects.select_related(
            'tournament', 'team1', 'team2', 'winner', 'stage', 'tournament__sport'
        ).order_by('-scheduled_time')

        # Фильтрация только по турниру (если зашли с конкретного турнира)
        tournament_id = self.kwargs.get('tournament_id')
        if tournament_id:
            queryset = queryset.filter(tournament_id=tournament_id)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tournament_id = self.kwargs.get('tournament_id')

        if tournament_id:
            tournament = get_object_or_404(Tournament, pk=tournament_id)
            context['title'] = f'Матчи: {tournament.name}'
            context['tournament'] = tournament
        else:
            context['title'] = 'Все матчи'

        return context

class MatchDetailView(DetailView):
    model = Match
    template_name = 'main/match_detail.html'
    context_object_name = 'match'

    def get_queryset(self):
        return Match.objects.select_related(
            'tournament', 'team1', 'team2', 'winner', 'stage'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = str(self.object)
        return context


class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff


class TournamentCreateView(AdminRequiredMixin, CreateView):
    model = Tournament
    fields = [
        'name', 'start_date', 'end_date', 'prize_pool', 'official_url',
        'description', 'format_type', 'max_teams', 'status'
    ]
    template_name = 'main/tournament_form.html'
    success_url = reverse_lazy('tournament-list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Создать турнир'
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Турнир успешно создан')
        return super().form_valid(form)

class PlayerListView(ListView):
    model = Player
    template_name = 'main/player_list.html'
    context_object_name = 'players'
    paginate_by = 30

    def get_queryset(self):
        return Player.objects.select_related('team', 'sport').filter(is_active=True).order_by('last_name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Игроки'
        return context

class TournamentUpdateView(AdminRequiredMixin, UpdateView):
    model = Tournament
    fields = [
        'name', 'start_date', 'end_date', 'prize_pool', 'official_url',
        'description', 'format_type', 'max_teams', 'status'
    ]
    template_name = 'main/tournament_form.html'
    success_url = reverse_lazy('tournament-list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Редактировать турнир'
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Турнир успешно обновлён')
        return super().form_valid(form)


class TournamentDeleteView(AdminRequiredMixin, DeleteView):
    model = Tournament
    template_name = 'main/tournament_confirm_delete.html'
    success_url = reverse_lazy('tournament-list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Турнир успешно удалён')
        return super().delete(request, *args, **kwargs)


class TeamCreateView(AdminRequiredMixin, CreateView):
    model = Team
    fields = [
        'name', 'short_name', 'logo', 'country', 'city',
        'description'
    ]
    template_name = 'main/team_form.html'
    success_url = reverse_lazy('team-list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Добавить команду'
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Команда успешно добавлена')
        return super().form_valid(form)


class PlayerCreateView(AdminRequiredMixin, CreateView):
    model = Player
    fields = [
        'first_name', 'last_name', 'nickname', 'photo',
        'team', 'is_active'
    ]
    template_name = 'main/player_form.html'

    def get_success_url(self):
        return reverse_lazy('team-detail', kwargs={'pk': self.kwargs['team_id']})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Добавить игрока'
        context['team'] = get_object_or_404(Team, pk=self.kwargs['team_id'])
        return context

    def form_valid(self, form):
        form.instance.team_id = self.kwargs['team_id']
        messages.success(self.request, 'Игрок успешно добавлен')
        return super().form_valid(form)


class SportListView(ListView):
    model = Sport
    template_name = 'main/sports_list.html'
    context_object_name = 'sports'
    ordering = ['name']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Виды спорта'
        return context


class TournamentsBySportView(ListView):
    model = Tournament
    template_name = 'main/tournament_list_by_sport.html'
    context_object_name = 'tournaments'
    paginate_by = 10

    def get_queryset(self):
        sport_slug = self.kwargs['sport_slug']
        sport = get_object_or_404(Sport, slug=sport_slug)
        today = timezone.now().date()
        status = self.request.GET.get('status')

        queryset = Tournament.objects.filter(sport=sport).exclude(status='draft').prefetch_related('teams')

        if status == 'upcoming':
            return queryset.filter(start_date__gt=today).order_by('start_date')
        elif status == 'ongoing':
            return queryset.filter(
                start_date__lte=today
            ).filter(
                Q(end_date__isnull=True) | Q(end_date__gte=today)
            ).order_by('-start_date')
        elif status == 'completed':
            return queryset.filter(
                end_date__isnull=False,
                end_date__lt=today
            ).order_by('-end_date')
        else:
            return queryset.order_by('-start_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sport = get_object_or_404(Sport, slug=self.kwargs['sport_slug'])
        context['title'] = f'Турниры по {sport.name}'
        context['sport'] = sport
        context['current_status'] = self.request.GET.get('status', 'all')
        return context

class MatchUpdateView(AdminRequiredMixin, UpdateView):
    model = Match
    fields = [
        'team1', 'team2', 'team1_score', 'team2_score',
        'scheduled_time', 'status'
    ]
    template_name = 'main/match_form.html'

    def get_success_url(self):
        return reverse_lazy('tournament-detail', kwargs={'pk': self.object.tournament_id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Редактировать матч'
        return context

    def form_valid(self, form):
        match = form.save()
        if match.status == 'completed':
            match.update_winner()
        messages.success(self.request, 'Результат матча сохранён')
        return redirect(self.get_success_url())


class AboutPageView(TemplateView):
    template_name = 'main/about.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'О нашем проекте'
        return context