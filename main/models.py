from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator

class Sport(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Название вида спорта")
    slug = models.SlugField(max_length=100, unique=True, blank=True, verbose_name="URL-метка")
    description = models.TextField(blank=True, verbose_name="Описание")

    class Meta:
        verbose_name = "Вид спорта"
        verbose_name_plural = "Виды спорта"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('tournaments-by-sport', kwargs={'sport_slug': self.slug})


class Team(models.Model):
    name = models.CharField(max_length=200, verbose_name="Название команды")
    short_name = models.CharField(max_length=50, blank=True, verbose_name="Короткое название")
    logo = models.ImageField(upload_to='team_logos/', blank=True, null=True, verbose_name="Логотип")
    country = models.CharField(max_length=100, blank=True, verbose_name="Страна")
    city = models.CharField(max_length=100, blank=True, verbose_name="Город")
    region = models.CharField(max_length=100, blank=True, verbose_name="Регион")

    sport = models.ForeignKey(
        Sport,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teams',
        verbose_name="Вид спорта"
    )

    description = models.TextField(blank=True, verbose_name="Описание")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Команда"
        verbose_name_plural = "Команды"
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_players_count(self):
        return self.players.filter(is_active=True).count()


class Player(models.Model):
    first_name = models.CharField(max_length=100, verbose_name="Имя")
    last_name = models.CharField(max_length=100, verbose_name="Фамилия")
    nickname = models.CharField(max_length=100, blank=True, verbose_name="Никнейм")
    photo = models.ImageField(upload_to='player_photos/', blank=True, null=True, verbose_name="Фото")

    team = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='players',
        verbose_name="Команда"
    )

    # Новая связь: каждый игрок — представитель вида спорта
    sport = models.ForeignKey(
        Sport,
        on_delete=models.CASCADE,
        related_name='players',
        verbose_name="Вид спорта",
        null = True,
        blank = True
    )

    is_active = models.BooleanField(default=True, verbose_name="Активен")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Игрок"
        verbose_name_plural = "Игроки"
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f"{self.last_name} {self.first_name}" + (f" ({self.nickname})" if self.nickname else "")

class Tournament(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Черновик'),
        ('registration', 'Регистрация'),
        ('active', 'Активен'),
        ('completed', 'Завершён'),
    ]


    sport = models.ForeignKey(
        Sport,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tournaments',
        verbose_name="Вид спорта"
    )

    name = models.CharField(max_length=200, verbose_name="Название турнира")
    start_date = models.DateField(verbose_name="Дата начала")
    end_date = models.DateField(blank=True, null=True, verbose_name="Дата окончания")
    prize_pool = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Призовой фонд", default=0)
    official_url = models.URLField(blank=True, verbose_name="Официальный сайт")
    description = models.TextField(blank=True, verbose_name="Описание")
    format_type = models.CharField(max_length=200, verbose_name="Формат проведения", blank=True)
    max_teams = models.IntegerField(blank=True, null=True, verbose_name="Макс. количество команд")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name="Статус")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Турнир"
        verbose_name_plural = "Турниры"
        ordering = ['-start_date']

    def __str__(self):
        return self.name

    @property
    def dynamic_status(self):
        today = timezone.now().date()
        if self.status == 'completed':
            return 'Завершён'
        if self.start_date > today:
            return 'Предстоит'
        elif self.end_date and self.end_date < today:
            return 'Завершён'
        else:
            return 'Текущий'

    def update_status_if_needed(self):
        """Обновляет статус турнира, если дата окончания прошла."""
        if self.status in ['active', 'registration'] and self.end_date:
            today = timezone.now().date()
            if self.end_date < today:
                self.status = 'completed'
                self.save(update_fields=['status'])

    def get_prize_pool_display(self):
        if self.prize_pool >= 1000000:
            return f"${self.prize_pool / 1000000:.1f}M"
        elif self.prize_pool >= 1000:
            return f"${self.prize_pool / 1000:.0f}K"
        return f"${self.prize_pool}"

    def get_registered_teams_count(self):
        return self.teams.count()


class TournamentTeam(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='teams')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='tournaments')
    registration_date = models.DateTimeField(auto_now_add=True)
    seed_number = models.IntegerField(blank=True, null=True, verbose_name="Посев")
    status = models.CharField(max_length=20, choices=[
        ('registered', 'Зарегистрирована'),
        ('confirmed', 'Подтверждена'),
        ('disqualified', 'Дисквалифицирована'),
    ], default='registered')
    final_rank = models.IntegerField(blank=True, null=True, verbose_name="Итоговое место")

    class Meta:
        verbose_name = "Участник турнира"
        verbose_name_plural = "Участники турнира"
        unique_together = ['tournament', 'team']
        ordering = ['seed_number']

    def __str__(self):
        return f"{self.team.name} в {self.tournament.name}"


class TournamentStage(models.Model):
    STAGE_TYPES = [
        ('group', 'Групповой этап'),
        ('knockout', 'Плей-офф'),
        ('final', 'Финал'),
    ]

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='stages')
    name = models.CharField(max_length=100, verbose_name="Название этапа")
    stage_type = models.CharField(max_length=50, choices=STAGE_TYPES, verbose_name="Тип этапа")
    order_index = models.IntegerField(verbose_name="Порядок этапа")
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)

    class Meta:
        verbose_name = "Этап турнира"
        verbose_name_plural = "Этапы турнира"
        ordering = ['order_index']

    def __str__(self):
        return f"{self.tournament.name} — {self.name}"


class Match(models.Model):
    STATUS_CHOICES = [
        ('scheduled', 'Запланирован'),
        ('in_progress', 'Идёт'),
        ('completed', 'Завершён'),
        ('postponed', 'Перенесён'),
    ]

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='matches')
    stage = models.ForeignKey(TournamentStage, on_delete=models.CASCADE, related_name='matches')

    round_name = models.CharField(max_length=50, verbose_name="Раунд", default="1/8 финала")

    team1 = models.ForeignKey(Team, on_delete=models.PROTECT, related_name='matches_as_team1')
    team2 = models.ForeignKey(Team, on_delete=models.PROTECT, related_name='matches_as_team2')

    team1_score = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    team2_score = models.IntegerField(default=0, validators=[MinValueValidator(0)])

    winner = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, related_name='won_matches')

    scheduled_time = models.DateTimeField(verbose_name="Время начала")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')

    next_match = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='previous_matches', verbose_name="Следующий матч")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Матч"
        verbose_name_plural = "Матчи"
        ordering = ['scheduled_time']

    def __str__(self):
        return f"{self.team1.name} vs {self.team2.name}"

    def update_winner(self):
        if self.status != 'completed':
            return None
        if self.team1_score > self.team2_score:
            self.winner = self.team1
        elif self.team2_score > self.team1_score:
            self.winner = self.team2
        else:
            self.winner = None
        self.save(update_fields=['winner'])
        return self.winner
