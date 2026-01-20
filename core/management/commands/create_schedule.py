import datetime
import random
from django.core.management.base import BaseCommand
from core.models import Team, Match, League

class Command(BaseCommand):
    help = 'Генерує "розмитий" календар: ліги грають у різні дні, сезон триває ~3 місяці'

    def handle(self, *args, **kwargs):
        # 1. Очищення
        Match.objects.filter(is_played=False).delete()
        
        leagues = list(League.objects.all())
        total_matches = 0
        
        # Старт сезону
        today = datetime.date.today()
        # Починаємо з завтрашнього дня
        start_season_date = today + datetime.timedelta(days=1)

        print(f"🗓️ Генерація Smart-календаря. Старт: {start_season_date}")

        # Проходимо по лігах
        for index, league in enumerate(leagues):
            teams = list(Team.objects.filter(league=league))
            
            if len(teams) < 2: continue
            if len(teams) % 2 != 0: teams.append(None)

            n = len(teams)
            matches_per_round = n // 2
            rounds = (n - 1) * 2 
            
            # --- ЛОГІКА РОЗКИДУ ДАТ ---
            # Зсув старту для кожної ліги, щоб вони не грали в один день
            # Ліга 0 стартує в день 0, Ліга 1 в день 1, Ліга 2 в день 2...
            # Якщо ліг багато, вони зацикляться (mod 3), створюючи рівномірне навантаження
            start_offset = index % 3 
            
            # Інтервал між турами: 3 дні (щоб вмістити 38 турів у ~114 днів = 3.5 місяці)
            # Можна поставити 2 дні, тоді буде 76 днів (2.5 місяці) - дуже інтенсивно
            match_interval = 3 
            
            current_date = start_season_date + datetime.timedelta(days=start_offset)

            print(f"🏆 {league.name} (Турів: {rounds}). Старт: {current_date}")

            # Round Robin алгоритм
            teams_copy = teams[:]

            for round_num in range(1, rounds + 1):
                for i in range(matches_per_round):
                    t1 = teams_copy[i]
                    t2 = teams_copy[n - 1 - i]

                    if t1 and t2:
                        if round_num <= (n - 1):
                            if i % 2 == 0: home, away = t1, t2
                            else: home, away = t2, t1
                        else:
                            if i % 2 == 0: home, away = t2, t1
                            else: home, away = t1, t2

                        # Випадковий час (вечірні матчі)
                        match_time = datetime.time(random.randint(18, 21), random.choice([0, 15, 30, 45]))
                        match_datetime = datetime.datetime.combine(current_date, match_time)

                        Match.objects.create(
                            home_team=home,
                            away_team=away,
                            date_time=match_datetime,
                            is_played=False
                        )
                        total_matches += 1

                teams_copy = [teams_copy[0]] + [teams_copy[-1]] + teams_copy[1:-1]
                
                # Наступний тур цієї ліги через N днів
                current_date += datetime.timedelta(days=match_interval)

        print(f"✅ Готово! Створено {total_matches} матчів. Навантаження розподілено.")
