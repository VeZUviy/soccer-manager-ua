from django.db import models
from django.contrib.auth.models import User
import datetime
import math

# --- КОНСТАНТИ ---
POSITION_CHOICES = (
    ('GK', 'Goalkeeper'),
    ('DEF', 'Defender'),
    ('MID', 'Midfielder'),
    ('FWD', 'Forward'),
)

# --- ЛІГА ТА КОМАНДИ ---

class League(models.Model):
    name = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    level = models.IntegerField(default=1)

    def __str__(self):
        return self.name

class Team(models.Model):
    name = models.CharField(max_length=100)
    league = models.ForeignKey(League, on_delete=models.CASCADE)
    budget = models.BigIntegerField(default=10000000)
    
    # Інфраструктура
    stadium_level = models.IntegerField(default=1)
    training_level = models.IntegerField(default=1)
    
    # Менеджер (User)
    manager = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.name

# --- ГРАВЦІ ---

class Player(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    team = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, related_name='players')
    position = models.CharField(choices=POSITION_CHOICES, max_length=3)
    birth_date = models.DateField()
    
    # --- СКІЛИ (5 основних) ---
    skill_power = models.IntegerField(default=50)      # Сила / Рефлекси
    skill_speed = models.IntegerField(default=50)      # Швидкість / Реакція
    skill_defending = models.IntegerField(default=50)  # Відбір / Вихід
    skill_positioning = models.IntegerField(default=50) # Позиція
    skill_finishing = models.IntegerField(default=50)   # Удар / Винос
    
    stamina = models.IntegerField(default=100)
    
    # Мораль (0-100) та її історія
    morale = models.IntegerField(default=75)
    morale_history = models.JSONField(default=list) 

    # Статистика
    matches_played = models.IntegerField(default=0)
    goals_scored = models.IntegerField(default=0)
    
    # Талант (1-9)
    talent = models.IntegerField(default=3)

    # Трансферні дані
    market_value = models.BigIntegerField(default=50000)
    is_transfer_listed = models.BooleanField(default=False)
    transfer_price = models.BigIntegerField(default=0)

    # --- СТАТУС (Основа/Запас) ---
    is_starter = models.BooleanField(default=False) 

    @property
    def overall(self):
        return int((self.skill_power + self.skill_speed + self.skill_defending + self.skill_positioning + self.skill_finishing) / 5)

    @property
    def age(self):
        today = datetime.date.today()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))

    def calculate_market_value(self):
        # 1. БАЗА
        base_value = (self.overall ** 3) * 10 
        
        # 2. МНОЖНИКИ
        talent_mult = 1 + (self.talent * 0.2)
        
        age = self.age
        if age < 20: age_mult = 1.5
        elif age < 25: age_mult = 1.3
        elif age < 30: age_mult = 1.0
        elif age < 33: age_mult = 0.8
        else: age_mult = 0.5

        pos_mult = 1.0
        if self.position == 'FWD': pos_mult = 1.2
        elif self.position == 'MID': pos_mult = 1.1
        elif self.position == 'GK': pos_mult = 0.9

        # Фінальна формула
        final_value = base_value * talent_mult * age_mult * pos_mult
        
        self.market_value = int(round(final_value / 1000) * 1000)
        if self.market_value < 10000: self.market_value = 10000
        self.save()

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

# --- АРХІВ СЕЗОНІВ ---

class PlayerSeasonHistory(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='history')
    season_year = models.CharField(max_length=20)
    team_name = models.CharField(max_length=100)
    matches = models.IntegerField()
    goals = models.IntegerField()

    def __str__(self):
        return f"{self.player} - {self.season_year}"

# --- МАТЧІ ---

class Match(models.Model):
    home_team = models.ForeignKey(Team, related_name='home_matches', on_delete=models.CASCADE)
    away_team = models.ForeignKey(Team, related_name='away_matches', on_delete=models.CASCADE)
    date_time = models.DateTimeField()
    is_played = models.BooleanField(default=False)
    home_score = models.IntegerField(default=0)
    away_score = models.IntegerField(default=0)
    match_log = models.JSONField(default=list)

    def __str__(self):
        return f"{self.home_team} vs {self.away_team}"

# --- ІСТОРІЯ ТРАНСФЕРІВ ---

class TransferHistory(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE)
    old_team = models.ForeignKey(Team, related_name='transfers_out', on_delete=models.SET_NULL, null=True)
    new_team = models.ForeignKey(Team, related_name='transfers_in', on_delete=models.SET_NULL, null=True)
    date = models.DateField(auto_now_add=True)
    price = models.BigIntegerField()

    def __str__(self):
        return f"{self.player} ({self.old_team} -> {self.new_team})"
