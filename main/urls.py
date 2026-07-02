from django.urls import path
from .views import (
    HomePageView, AboutPageView,
    TournamentListView, TournamentDetailView,
    TournamentCreateView, TournamentUpdateView, TournamentDeleteView,
    TeamListView, TeamDetailView, TeamCreateView,
    PlayerCreateView,
    MatchListView, MatchDetailView, MatchUpdateView, SportListView, TournamentsBySportView, PlayerListView
)

urlpatterns = [
    path('', HomePageView.as_view(), name='home'),
    path('about/', AboutPageView.as_view(), name='about'),

    path('tournaments/', TournamentListView.as_view(), name='tournament-list'),
    path('tournaments/<str:status>/', TournamentListView.as_view(), name='tournament-list-status'),
    path('tournament/<int:pk>/', TournamentDetailView.as_view(), name='tournament-detail'),
    path('tournament/create/', TournamentCreateView.as_view(), name='tournament-create'),
    path('tournament/<int:pk>/update/', TournamentUpdateView.as_view(), name='tournament-update'),
    path('tournament/<int:pk>/delete/', TournamentDeleteView.as_view(), name='tournament-delete'),

    path('teams/', TeamListView.as_view(), name='team-list'),
    path('team/<int:pk>/', TeamDetailView.as_view(), name='team-detail'),
    path('team/create/', TeamCreateView.as_view(), name='team-create'),
    path('team/<int:team_id>/player/add/', PlayerCreateView.as_view(), name='player-create'),

    path('matches/', MatchListView.as_view(), name='match-list'),
    path('tournament/<int:tournament_id>/matches/', MatchListView.as_view(), name='tournament-matches'),
    path('match/<int:pk>/', MatchDetailView.as_view(), name='match-detail'),
    path('match/<int:pk>/update/', MatchUpdateView.as_view(), name='match-update'),
    path('sports/', SportListView.as_view(), name='sports-list'),
    path('sports/<slug:sport_slug>/', TournamentsBySportView.as_view(), name='tournaments-by-sport'),
    path('players/', PlayerListView.as_view(), name='player-list'),
]