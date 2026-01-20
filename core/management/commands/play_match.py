from django.utils import timezone
import random
import time
from django.core.management.base import BaseCommand
from core.models import Team, Match

class Command(BaseCommand):
    help = 'Симуляція матчу між двома командами'

    def handle(self, *args, **kwargs):
        # 1. Беремо команди (Динамо і Шахтар)
        team_home = Team.objects.get(name='Dynamo Kyiv')
        team_away = Team.objects.get(name='Shakhtar Donetsk')

        self.stdout.write(self.style.WARNING(f"🔥 МАТЧ РОЗПОЧАТО: {team_home.name} vs {team_away.name} 🔥"))
        print("-" * 50)

        # 2. Збираємо склади (беремо перших 11 гравців)
        # У майбутньому тут буде тактика, яку виставив юзер
        squad_home = list(team_home.players.all()[:11])
        squad_away = list(team_away.players.all()[:11])

        # 3. Рахуємо силу команд (середнє арифметичне)
        power_home = sum([p.skill_passing + p.skill_finishing for p in squad_home]) / 11
        power_away = sum([p.skill_passing + p.skill_finishing for p in squad_away]) / 11
        
        score_home = 0
        score_away = 0
        match_log = []

                        # 4. Цикл матчу (90 хвилин)
        for minute in range(1, 91):
            
            # --- ЕТАП 1: ВИЗНАЧЕННЯ ПОДІЇ ---
            # Шанс на якусь подію - 30% кожну хвилину (буде густо!)
            event_roll = random.randint(1, 100)
            
            # 5% - ГРУБИЙ ФОЛ / КАРТКА
            if event_roll <= 5:
                foul_team = random.choice([team_home, team_away])
                player = random.choice([p for p in (squad_home if foul_team == team_home else squad_away)])
                card_type = "🟨" if random.randint(1, 10) > 1 else "🟥"
                match_log.append(f"{card_type} {minute}' {player.last_name} отримує картку за грубий фол!")
                continue # Переходимо до наступної хвилини

            # 15% - АТАКА (Удар по воротах)
            elif event_roll <= 20: 
                # Визначаємо, хто атакує (залежить від сили команди)
                mid_home = power_home * random.uniform(0.9, 1.1)
                mid_away = power_away * random.uniform(0.9, 1.1)
                
                if mid_home > mid_away:
                    attacker_team, defender_team = team_home, team_away
                    attacker_squad, defender_squad = squad_home, squad_away
                else:
                    attacker_team, defender_team = team_away, team_home
                    attacker_squad, defender_squad = squad_away, squad_home

                striker = random.choice([p for p in attacker_squad if p.position in ['FWD', 'MID']])
                keeper = [p for p in defender_squad if p.position == 'GK'][0]

                # Формула удару: Скіл + Рандом (-20...20)
                shoot_val = striker.skill_finishing + random.randint(-20, 20)
                save_val = keeper.skill_goalkeeping + random.randint(-20, 20)

                if shoot_val > save_val + 10: # ГОЛ (треба перебити воротаря на 10 пунктів)
                    if attacker_team == team_home: score_home += 1
                    else: score_away += 1
                    match_log.append(f"⚽ {minute}' ГОООЛ! {striker.last_name} ({attacker_team.name}) відкриває рахунок!")
                    self.stdout.write(self.style.SUCCESS(f"GOAL {minute}'"))
                
                elif shoot_val > save_val: # Сейв
                    match_log.append(f"🧤 {minute}' {keeper.last_name} тягне м'яч після удару {striker.last_name}!")
                
                else: # Промах
                    match_log.append(f"❌ {minute}' {striker.last_name} б'є повз ворота.")

            # 10% - КУТОВИЙ або ОФСАЙД (Атмосфера)
            elif event_roll <= 30:
                event_type = random.choice(["🚩 Кутовий", "🏳️ Офсайд"])
                team_name = team_home.name if random.choice([True, False]) else team_away.name
                match_log.append(f"{event_type} біля воріт {team_name}.")
            
            # Решта часу (70%) - просто гра без записів у лог



        print("-" * 50)
        self.stdout.write(self.style.WARNING(f"🏁 КІНЕЦЬ МАТЧУ: {team_home.name} {score_home} - {score_away} {team_away.name}"))

        # 5. Зберігаємо результат в історію
        Match.objects.create(
            home_team=team_home,
            away_team=team_away,
            date_time=timezone.now(),
            is_played=True,
            home_score=score_home,
            away_score=score_away,
            match_log=match_log
        )
