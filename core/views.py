import calendar
from django.shortcuts import render, get_object_or_404, redirect
from django.db import models
from django.db.models import Q
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
import datetime
from django.utils import timezone

# Імпорт моделей
from .models import Match, Team, League, Player, TransferHistory, PlayerSeasonHistory

# Імпорт рушія гри
from core.game_engine import simulate_match


# --- ГОЛОВНА: КАБІНЕТ МЕНЕДЖЕРА ---
# 2. ОНОВЛЕНИЙ DASHBOARD (РЕАЛЬНИЙ ЧАС)
@login_required
def dashboard(request):
    my_team = getattr(request.user, 'team', None)
    if not my_team: return redirect('select_team')

    # --- REAL TIME CHECK ---
    # Перевіряємо, чи є матчі, час яких вже минув, але вони ще не зіграні
    now = timezone.now()
    
    pending_matches = Match.objects.filter(
        date_time__lte=now,  # Час матчу <= поточному часу
        is_played=False
    )

    if pending_matches.exists():
        print(f"⏰ Час настав! Авто-симуляція {pending_matches.count()} матчів...")
        for match in pending_matches:
            simulate_match(match) # Ця функція тепер має враховувати склад
        
        return redirect('home') # Перезавантажуємо, щоб побачити результат

    # --- ЗВИЧАЙНИЙ ВІВІД ---
    next_match = Match.objects.filter(
        (Q(home_team=my_team) | Q(away_team=my_team)) & Q(is_played=False)
    ).order_by('date_time').first()

    last_match = Match.objects.filter(
        (Q(home_team=my_team) | Q(away_team=my_team)) & Q(is_played=True)
    ).order_by('-date_time').first()

    all_leagues = League.objects.all().order_by('id')

    return render(request, 'dashboard.html', {
        'my_team': my_team,
        'next_match': next_match,
        'last_match': last_match,
        'all_leagues': all_leagues
    })

# --- ТУРНІРНА ТАБЛИЦЯ ---
def league_table(request, league_id=None):
    # 1. Визначаємо, яку лігу показувати
    if league_id:
        active_league = get_object_or_404(League, pk=league_id)
    else:
        # Якщо ID не передано, показуємо лігу гравця
        if request.user.is_authenticated and hasattr(request.user, 'team') and request.user.team:
            active_league = request.user.team.league
        else:
            active_league = League.objects.first()
    
    if not active_league:
        return render(request, 'table.html', {'table': [], 'active_league': None})

    # 2. Фільтруємо команди цієї ліги
    teams = Team.objects.filter(league=active_league)
    table_data = []
    
    # 3. Розрахунок таблиці
    for team in teams:
        wins, draws, losses, gf, ga = 0, 0, 0, 0, 0
        
        # Беремо матчі тільки цієї ліги
        team_matches = Match.objects.filter(
            (Q(home_team=team) | Q(away_team=team)) & Q(is_played=True)
        ).order_by('date_time')
        
        form_guide = [] 
        for m in team_matches:
            if m.home_team == team:
                goals_scored, goals_conceded = m.home_score, m.away_score
            else:
                goals_scored, goals_conceded = m.away_score, m.home_score
            
            gf += goals_scored
            ga += goals_conceded
            
            if goals_scored > goals_conceded:
                wins += 1; form_guide.append('W')
            elif goals_scored == goals_conceded:
                draws += 1; form_guide.append('D')
            else:
                losses += 1; form_guide.append('L')

        played = wins + draws + losses
        points = (wins * 3) + draws
        goal_diff = gf - ga
        
        table_data.append({
            'team': team, 'played': played, 'wins': wins, 'draws': draws, 'losses': losses,
            'gf': gf, 'ga': ga, 'gd': goal_diff, 'points': points, 'form': form_guide[-5:]
        })
    
    table_data.sort(key=lambda x: (x['points'], x['gd'], x['gf']), reverse=True)
    
    # 4. Додаткові дані для бічної панелі (тільки для цієї ліги)
    league_team_ids = teams.values_list('id', flat=True)
    
    last_matches = Match.objects.filter(
        home_team__id__in=league_team_ids, is_played=True
    ).order_by('-date_time')[:8]
    
    next_matches = Match.objects.filter(
        home_team__id__in=league_team_ids, is_played=False
    ).order_by('date_time')[:8]
    
    top_scorers = Player.objects.filter(
        team__league=active_league, goals_scored__gt=0
    ).order_by('-goals_scored')[:10]
    
    my_team = None
    if request.user.is_authenticated:
        my_team = Team.objects.filter(manager=request.user).first()
    
    return render(request, 'table.html', {
        'table': table_data, 
        'active_league': active_league, # Щоб знати заголовок
        'last_matches': last_matches,
        'next_matches': next_matches,
        'top_scorers': top_scorers,
        'my_team': my_team,
        'games_left': Match.objects.filter(home_team__league=active_league, is_played=False).exists()
    })


def calendar_view(request):
    # 1. Знаходимо команду гравця
    my_team = None
    if request.user.is_authenticated:
        my_team = Team.objects.filter(manager=request.user).first()

    # Якщо команди немає, відправляємо на вибір
    if not my_team:
        return redirect('select_team')

    # 2. Визначаємо межі сезону (по ВСІХ матчах ліги, щоб календар мав правильну довжину)
    all_season_matches = Match.objects.all().order_by('date_time')
    
    if not all_season_matches.exists():
        return render(request, 'calendar.html', {'months': [], 'my_team': my_team})

    start_date = all_season_matches.first().date_time.date()
    end_date = all_season_matches.last().date_time.date()

    # 3. Беремо ТІЛЬКИ матчі гравця для відображення
    my_matches = Match.objects.filter(
        Q(home_team=my_team) | Q(away_team=my_team)
    ).order_by('date_time')

    # 4. Групуємо ці матчі по датах
    matches_by_date = {}
    for m in my_matches:
        d_str = m.date_time.date().isoformat() # "YYYY-MM-DD"
        if d_str not in matches_by_date:
            matches_by_date[d_str] = []
        matches_by_date[d_str].append(m)

    # 5. Генеруємо сітку календаря
    calendar_data = []
    
    # Починаємо з першого місяця сезону
    curr_year, curr_month = start_date.year, start_date.month
    end_year, end_month = end_date.year, end_date.month

    # Цикл по місяцях
    while (curr_year < end_year) or (curr_year == end_year and curr_month <= end_month):
        cal_matrix = calendar.monthcalendar(curr_year, curr_month)
        
        month_weeks = []
        for week in cal_matrix:
            week_days = []
            for day in week:
                if day == 0:
                    week_days.append(None) # Пусто
                else:
                    day_date = datetime.date(curr_year, curr_month, day)
                    day_str = day_date.isoformat()
                    
                    # Перевіряємо, чи є НАШІ матчі в цей день
                    day_matches = matches_by_date.get(day_str, [])
                    
                    week_days.append({
                        'day': day,
                        'date': day_date,
                        'matches': day_matches,
                        'is_today': day_date == datetime.date.today()
                    })
            month_weeks.append(week_days)

        month_name = datetime.date(curr_year, curr_month, 1).strftime("%B %Y")
        
        calendar_data.append({
            'name': month_name,
            'weeks': month_weeks
        })

        # Перехід до наступного місяця
        curr_month += 1
        if curr_month > 12:
            curr_month = 1
            curr_year += 1

    return render(request, 'calendar.html', {'months': calendar_data, 'my_team': my_team})

def simulate_match(match_obj):
    # --- 1. ВИБІР ГРАВЦІВ (ВИПРАВЛЕНО) ---
    
    # === HOME TEAM ===
    home_starters_qs = match_obj.home_team.players.filter(is_starter=True)
    
    if home_starters_qs.count() < 11:
        # Якщо немає 11 гравців основи, беремо всіх і сортуємо Python-ом
        all_home = list(match_obj.home_team.players.all())
        # Сортуємо за overall (від найбільшого до найменшого)
        all_home.sort(key=lambda p: p.overall, reverse=True)
        home_players = all_home[:11]
    else:
        home_players = list(home_starters_qs)

    # === AWAY TEAM ===
    away_starters_qs = match_obj.away_team.players.filter(is_starter=True)
    
    if away_starters_qs.count() < 11:
        all_away = list(match_obj.away_team.players.all())
        all_away.sort(key=lambda p: p.overall, reverse=True)
        away_players = all_away[:11]
    else:
        away_players = list(away_starters_qs)


    # --- 2. РОЗРАХУНОК СИЛИ (Ваш існуючий код) ---
    # Важливо: переконайтеся, що далі ви використовуєте home_players / away_players
    
    home_power = sum([p.overall for p in home_players])
    away_power = sum([p.overall for p in away_players])
    
    # Додаємо бонус домашнього поля (+5% до сили)
    home_power = int(home_power * 1.05)

    # Логіка голів (проста версія на основі різниці сил)
    diff = home_power - away_power
    
    # Базові шанси
    home_goals = 0
    away_goals = 0
    
    # Чим більша різниця, тим більше голів
    import random # На випадок, якщо не імпортовано зверху
    
    if diff > 50:
        home_goals = random.randint(2, 5)
        away_goals = random.randint(0, 1)
    elif diff > 20:
        home_goals = random.randint(1, 3)
        away_goals = random.randint(0, 1)
    elif diff < -50:
        home_goals = random.randint(0, 1)
        away_goals = random.randint(2, 5)
    elif diff < -20:
        home_goals = random.randint(0, 1)
        away_goals = random.randint(1, 3)
    else:
        # Рівна гра
        home_goals = random.randint(0, 2)
        away_goals = random.randint(0, 2)

    # --- 3. ЗБЕРЕЖЕННЯ РЕЗУЛЬТАТУ ---
    match_obj.home_score = home_goals
    match_obj.away_score = away_goals
    match_obj.is_played = True
    match_obj.save()

    # --- 4. ОНОВЛЕННЯ СТАТИСТИКИ ГРАВЦІВ ---
    
    # Home Team
    for p in home_players:
        p.matches_played += 1
        # Втома: віднімаємо від 3 до 8 пунктів
        p.stamina = max(0, p.stamina - random.randint(3, 8))
        
        # Випадковий шанс забити гол (спрощено)
        if home_goals > 0 and random.randint(1, 10) > 8:
             p.goals_scored += 1
             home_goals -= 1 # "Розподіляємо" голи між гравцями
             
        p.save()

    # Away Team
    for p in away_players:
        p.matches_played += 1
        p.stamina = max(0, p.stamina - random.randint(3, 8))
        
        if away_goals > 0 and random.randint(1, 10) > 8:
             p.goals_scored += 1
             away_goals -= 1
             
        p.save()

    print(f"Match Played: {match_obj} ({match_obj.home_score}:{match_obj.away_score})")


@login_required
def manage_squad(request):
    my_team = getattr(request.user, 'team', None)
    if not my_team: return redirect('select_team')

    # ОБРОБКА КЛІКІВ
    if request.method == "POST":
        p_id = request.POST.get('player_id')
        action = request.POST.get('action')
        player = get_object_or_404(Player, id=p_id, team=my_team)

        if action == "remove":
            player.is_starter = False
            player.save()
        
        elif action == "add":
            # 1. Перевірка ліміту гравців (максимум 11)
            starters_count = Player.objects.filter(team=my_team, is_starter=True).count()
            
            if starters_count < 11:
                # 2. Перевірка на Воротаря (Тільки 1 в основі)
                if player.position == 'GK':
                    has_gk = Player.objects.filter(team=my_team, is_starter=True, position='GK').exists()
                    if has_gk:
                        # Якщо воротар вже є — нічого не робимо (або можна міняти місцями, але поки просто блокуємо)
                        return redirect('manage_squad')

                player.is_starter = True
                player.save()
        
        return redirect('manage_squad')

    # ОТРИМАННЯ ТА ОБРОБКА ГРАВЦІВ
    all_players = Player.objects.filter(team=my_team)
    
    players_list = []
    for p in all_players:
        # Розрахунок "Ефективного рейтингу" (OVR з урахуванням втоми)
        fatigue_factor = 1.0
        if p.stamina < 50: fatigue_factor = 0.8 + (p.stamina / 250) 
        elif p.stamina < 80: fatigue_factor = 0.95
        
        morale_bonus = 0
        if p.morale > 85: morale_bonus = 2
        elif p.morale < 40: morale_bonus = -3
        
        p.effective_ovr = int((p.overall * fatigue_factor) + morale_bonus)
        players_list.append(p)

    # Розділяємо на основу та запас
    starters = [p for p in players_list if p.is_starter]
    bench = [p for p in players_list if not p.is_starter]

    # --- НОВЕ СОРТУВАННЯ ЗАПАСУ ---
    # Порядок: GK (0), DEF (1), MID (2), FWD (3) -> потім за силою (effective_ovr)
    position_map = {'GK': 0, 'DEF': 1, 'MID': 2, 'FWD': 3}
    
    bench.sort(key=lambda x: (position_map.get(x.position, 4), -x.effective_ovr))

    # Групуємо основу по позиціях для поля
    pitch_gk = [p for p in starters if p.position == 'GK']
    pitch_def = [p for p in starters if p.position == 'DEF']
    pitch_mid = [p for p in starters if p.position == 'MID']
    pitch_fwd = [p for p in starters if p.position == 'FWD']

    return render(request, 'squad.html', {
        'starters_count': len(starters),
        'bench': bench,
        'pitch_gk': pitch_gk,
        'pitch_def': pitch_def,
        'pitch_mid': pitch_mid,
        'pitch_fwd': pitch_fwd,
    })




def play_next_tour(request):
    # 1. Знаходимо найближчий незіграний матч
    next_match_obj = Match.objects.filter(is_played=False).order_by('date_time').first()

    if not next_match_obj:
        return redirect('home') # Сезон завершено

    # 2. Визначаємо "Ігровий день"
    # Ми беремо дату цього матчу і граємо ТІЛЬКИ матчі цієї дати
    target_date = next_match_obj.date_time.date()

    # Фільтруємо матчі суворо за цією датою
    # (і старіші, якщо раптом якісь "зависли", щоб не ламати логіку)
    matches_today = Match.objects.filter(
        is_played=False, 
        date_time__date__lte=target_date
    )

    # 3. Граємо (симуляція)
    count = 0
    leagues_played = set()
    
    for match in matches_today:
        simulate_match(match)
        count += 1
        leagues_played.add(match.home_team.league.name)
        
    print(f"📅 День {target_date} завершено.") 
    print(f"⚽ Зіграно матчів: {count}. Ліги: {', '.join(leagues_played)}")
    
    return redirect('home')




# --- УПРАВЛІННЯ КОМАНДОЮ ТА ГРАВЦЯМИ ---

def team_detail(request, team_id):
    team = get_object_or_404(Team, pk=team_id)
    players = team.players.all().order_by(
        models.Case(
            models.When(position='GK', then=0),
            models.When(position='DEF', then=1),
            models.When(position='MID', then=2),
            models.When(position='FWD', then=3),
        ),
        '-market_value'
    )
    return render(request, 'team.html', {'team': team, 'players': players})

def player_profile(request, player_id):
    player = get_object_or_404(Player, pk=player_id)
    transfers = TransferHistory.objects.filter(player=player).order_by('-date')
    
    if player.position == 'GK':
        labels = {
            'power': 'Рефлекси (Сила)',
            'speed': 'Реакція (Швидкість)',
            'defending': 'Гра на виході',
            'positioning': 'Вибір позиції',
            'finishing': 'Винос м\'яча'
        }
    else:
        labels = {
            'power': 'Сила корпусу',
            'speed': 'Швидкість',
            'defending': 'Відбір',
            'positioning': 'Вибір позиції',
            'finishing': 'Удар'
        }

    return render(request, 'player_profile.html', {
        'p': player, 
        'transfers': transfers,
        'labels': labels
    })


# --- ТРАНСФЕРНИЙ РИНОК ---

def transfer_market(request):
    players_on_sale = Player.objects.filter(is_transfer_listed=True)
    my_team = None
    if request.user.is_authenticated:
        my_team = Team.objects.filter(manager=request.user).first()
        
    return render(request, 'market.html', {
        'players': players_on_sale, 
        'my_team': my_team
    })

@login_required
def sell_player(request, player_id):
    player = get_object_or_404(Player, pk=player_id)
    
    # БЕЗПЕКА: Чи це ваша команда?
    if not player.team or player.team.manager != request.user:
        return redirect('team_detail', team_id=player.team.id if player.team else 0)

    player.is_transfer_listed = True
    player.transfer_price = player.market_value 
    player.save()
    
    # Повертаємось у ПРОФАЙЛ
    return redirect('player_profile', player_id=player.id)

@login_required
def buy_player(request, player_id):
    player = get_object_or_404(Player, pk=player_id)
    try:
        buyer_team = Team.objects.get(manager=request.user)
    except Team.DoesNotExist:
        return redirect('select_team') 

    seller_team = player.team
    
    if seller_team == buyer_team:
        return redirect('market')

    if buyer_team.budget >= player.transfer_price:
        buyer_team.budget -= player.transfer_price
        if seller_team:
            seller_team.budget += player.transfer_price
            seller_team.save()
        
        # Історія трансферу
        TransferHistory.objects.create(
            player=player,
            old_team=seller_team,
            new_team=buyer_team,
            price=player.transfer_price
        )

        player.team = buyer_team
        player.is_transfer_listed = False 
        player.transfer_price = 0
        
        buyer_team.save()
        player.save()
    
    return redirect('market')


# --- НОВИЙ СЕЗОН ---

@login_required
def start_new_season(request):
    # 1. Зберігаємо історію поточного сезону в архів
    current_year = "2025/26"
    
    active_players = Player.objects.filter(matches_played__gt=0)
    history_records = []
    
    for p in active_players:
        history_records.append(PlayerSeasonHistory(
            player=p,
            season_year=current_year,
            team_name=p.team.name if p.team else "Free Agent",
            matches=p.matches_played,
            goals=p.goals_scored
        ))
    
    PlayerSeasonHistory.objects.bulk_create(history_records)

    # 2. Очищення статистики гравців
    print("⏳ Очищення статистики гравців...")
    all_players = Player.objects.all()
    players_to_update = []
    
    for p in all_players:
        p.matches_played = 0
        p.goals_scored = 0
        p.stamina = 100
        p.morale = 75
        p.morale_history = [] 
        players_to_update.append(p)
    
    Player.objects.bulk_update(
        players_to_update, 
        ['matches_played', 'goals_scored', 'stamina', 'morale', 'morale_history']
    )

    # --- 3. ГОЛОВНЕ ВИПРАВЛЕННЯ: ВИДАЛЕННЯ СТАРИХ МАТЧІВ ---
    # Видаляємо абсолютно всі матчі (і зіграні, і ні), щоб таблиця стала пустою
    Match.objects.all().delete()
    print("🗑️ Всі старі матчі видалено. Таблиця очищена.")

    # 4. Створюємо новий календар
    call_command('create_schedule')
    
    print("🔄 Новий сезон розпочато!")
    return redirect('home')





# --- АВТОРИЗАЦІЯ ---

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('select_team') 
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'registration/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def select_team(request):
    if Team.objects.filter(manager=request.user).exists():
        return redirect('home')
        
    if request.method == 'POST':
        team_id = request.POST.get('team_id')
        team = get_object_or_404(Team, pk=team_id)
        if team.manager is None:
            team.manager = request.user
            team.save()
            return redirect('home')
            
    free_teams = Team.objects.filter(manager__isnull=True)
    return render(request, 'select_team.html', {'teams': free_teams})
def match_detail(request, match_id):
    # Отримуємо матч за його ID або видаємо помилку 404
    match = get_object_or_404(Match, pk=match_id)
    
    return render(request, 'match_detail.html', {
        'match': match
    })
def team_detail(request, team_id):
    team = get_object_or_404(Team, pk=team_id)
    players = team.players.all().order_by('-overall') # Сортуємо за рейтингом
    
    return render(request, 'team.html', {
        'team': team,
        'players': players
    })
