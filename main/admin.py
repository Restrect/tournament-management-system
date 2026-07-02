# admin.py
from django import forms
from django.contrib import admin
from django.utils.html import format_html
from .models import Tournament, Team, Player, TournamentTeam, TournamentStage, Match, Sport


class TournamentAdminForm(forms.ModelForm):
    is_draft = forms.BooleanField(
        label="Черновик",
        required=False,
        help_text="Если отмечено — турнир скрыт от публики."
    )
    format_text = forms.CharField(
        label="Формат проведения",
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={'size': '60'}),
        help_text="Введите формат турнира (например: «Double Elimination, BO3»)."
    )

    class Meta:
        model = Tournament
        # ВАЖНО: указываем ТОЛЬКО те поля, которые НУЖНЫ в форме
        fields = ['name', 'sport', 'start_date', 'end_date', 'prize_pool', 'official_url',
                  'description', 'max_teams', 'format_text', 'is_draft']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            # Установка значений при редактировании
            self.fields['is_draft'].initial = (self.instance.status == 'draft')
            self.fields['format_text'].initial = self.instance.format_type

    def save(self, commit=True):
        obj = super().save(commit=False)
        # Обновляем status на основе галочки
        obj.status = 'draft' if self.cleaned_data['is_draft'] else 'active'
        # Обновляем формат
        obj.format_type = self.cleaned_data['format_text']
        if commit:
            obj.save()
        return obj



@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ['name', 'sport', 'country', 'city', 'region', 'get_players_count']
    list_filter = ['sport', 'country']
    search_fields = ['name', 'short_name']
    ordering = ['name']

    def get_players_count(self, obj):
        return obj.players.filter(is_active=True).count()
    get_players_count.short_description = 'Игроков'


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ['last_name', 'first_name', 'nickname', 'team', 'sport', 'is_active']
    list_filter = ['is_active', 'team', 'sport']
    search_fields = ['first_name', 'last_name', 'nickname']
    list_editable = ['is_active']
    ordering = ['last_name', 'first_name']

class TournamentTeamInline(admin.TabularInline):
    model = TournamentTeam
    extra = 0
    raw_id_fields = ['team']


class TournamentStageInline(admin.TabularInline):
    model = TournamentStage
    extra = 0


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    form = TournamentAdminForm
    list_display = [
        'name', 'start_date', 'end_date',
        'format_type', 'status', 'get_prize_pool_display', 'get_teams_count',
        'dynamic_status_display'
    ]
    list_filter = ['status', 'start_date']
    search_fields = ['name', 'description']
    date_hierarchy = 'start_date'
    ordering = ['-start_date']
    inlines = [TournamentTeamInline, TournamentStageInline]

    # ВАЖНО: указываем ТОЛЬКО те поля, которые должны отображаться в форме
    fields = (
        'name', 'sport', 'start_date', 'end_date', 'prize_pool', 'official_url',
        'description', 'format_text', 'max_teams', 'is_draft'
    )

    def get_prize_pool_display(self, obj):
        return obj.get_prize_pool_display()

    get_prize_pool_display.short_description = 'Призовой фонд'

    def get_teams_count(self, obj):
        return obj.teams.count()

    get_teams_count.short_description = 'Команд'

    def dynamic_status_display(self, obj):
        return obj.dynamic_status

    dynamic_status_display.short_description = 'Публичный статус'


# Остальные админки без изменений
@admin.register(TournamentStage)
class TournamentStageAdmin(admin.ModelAdmin):
    list_display = ['name', 'tournament', 'stage_type', 'order_index']
    list_filter = ['stage_type', 'tournament']
    ordering = ['tournament', 'order_index']

@admin.register(Sport)
class SportAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ['get_match_display', 'tournament', 'stage', 'scheduled_time', 'status', 'get_result']
    list_filter = ['status', 'tournament', 'stage', 'scheduled_time']
    search_fields = ['team1__name', 'team2__name']
    date_hierarchy = 'scheduled_time'
    ordering = ['-scheduled_time']
    raw_id_fields = ['team1', 'team2', 'winner', 'next_match']

    def get_match_display(self, obj):
        return f"{obj.team1.name} vs {obj.team2.name}"
    get_match_display.short_description = 'Матч'

    def get_result(self, obj):
        if obj.status == 'completed':
            return format_html(
                '<strong style="color: #28a745;">{} : {}</strong>',
                obj.team1_score, obj.team2_score
            )
        return obj.get_status_display()
    get_result.short_description = 'Результат'