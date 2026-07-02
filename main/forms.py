from django import forms
from .models import Tournament, Team, Player, Match, TournamentStage, TournamentTeam


class TournamentForm(forms.ModelForm):
    class Meta:
        model = Tournament
        fields = [
            'name', 'start_date', 'end_date', 'prize_pool', 'official_url',
            'description', 'format_type', 'max_teams', 'status'
        ]
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = [
            'name', 'short_name', 'logo', 'country', 'city',
            'founded_year', 'description', 'contact_email'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class PlayerForm(forms.ModelForm):
    class Meta:
        model = Player
        fields = [
            'first_name', 'last_name', 'nickname', 'date_of_birth',
            'country', 'photo', 'email', 'is_active'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
        }


class MatchForm(forms.ModelForm):
    class Meta:
        model = Match
        fields = [
            'team1', 'team2', 'team1_score', 'team2_score',
            'scheduled_time', 'actual_time', 'venue', 'status'
        ]
        widgets = {
            'scheduled_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'actual_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        tournament = kwargs.pop('tournament', None)
        super().__init__(*args, **kwargs)
        if tournament:
            team_ids = tournament.teams.values_list('team_id', flat=True)
            self.fields['team1'].queryset = Team.objects.filter(id__in=team_ids)
            self.fields['team2'].queryset = Team.objects.filter(id__in=team_ids)


class TournamentStageForm(forms.ModelForm):
    class Meta:
        model = TournamentStage
        fields = ['name', 'stage_type', 'order_index', 'start_date', 'end_date', 'description']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 2}),
        }


class TournamentGroupForm(forms.ModelForm):
    class Meta:
        model = TournamentTeam
        fields = ['name', 'description']