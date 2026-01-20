import random
from django.core.management.base import BaseCommand
from core.models import League, Team, Player
from faker import Faker

class Command(BaseCommand):
    help = 'Створює актуальні склади сезону 2024/25 (УПЛ + Топ-5)'

    def handle(self, *args, **kwargs):
        fake = Faker()
        
        # Актуальні списки команд сезону 2024/2025
        leagues_data = {
            'UPL': {
                'country': 'Ukraine',
                'teams': [
                    'Shakhtar Donetsk', 'Dynamo Kyiv', 'Kryvbas', 'Polissya', 'Rukh Lviv',
                    'LNZ Cherkasy', 'Zorya Luhansk', 'Kolos Kovalivka', 'Vorskla Poltava',
                    'Oleksandriya', 'Karpaty Lviv', 'Inhulets', 'Obolon Kyiv',
                    'Chornomorets', 'Veres Rivne', 'Livyi Bereg'
                ]
            },
            'Premier League': { # Англія (20)
                'country': 'England',
                'teams': [
                    'Manchester City', 'Arsenal', 'Liverpool', 'Aston Villa', 'Tottenham',
                    'Chelsea', 'Newcastle', 'Manchester Utd', 'West Ham', 'Crystal Palace',
                    'Brighton', 'Bournemouth', 'Fulham', 'Wolves', 'Everton',
                    'Brentford', 'Nottingham Forest', 'Leicester City', 'Ipswich Town', 'Southampton'
                ]
            },
            'La Liga': { # Іспанія (20)
                'country': 'Spain',
                'teams': [
                    'Real Madrid', 'Barcelona', 'Girona', 'Atletico Madrid', 'Athletic Bilbao',
                    'Real Sociedad', 'Betis', 'Villarreal', 'Valencia', 'Alaves',
                    'Osasuna', 'Getafe', 'Celta Vigo', 'Sevilla', 'Mallorca',
                    'Las Palmas', 'Rayo Vallecano', 'Leganes', 'Valladolid', 'Espanyol'
                ]
            },
            'Serie A': { # Італія (20)
                'country': 'Italy',
                'teams': [
                    'Inter Milan', 'AC Milan', 'Juventus', 'Atalanta', 'Bologna',
                    'Roma', 'Lazio', 'Fiorentina', 'Torino', 'Napoli',
                    'Genoa', 'Monza', 'Verona', 'Lecce', 'Udinese',
                    'Cagliari', 'Empoli', 'Parma', 'Como', 'Venezia'
                ]
            },
            'Bundesliga': { # Німеччина (18)
                'country': 'Germany',
                'teams': [
                    'Leverkusen', 'Stuttgart', 'Bayern Munich', 'RB Leipzig', 'Dortmund',
                    'Eintracht Frankfurt', 'Hoffenheim', 'Heidenheim', 'Werder Bremen', 'Freiburg',
                    'Augsburg', 'Wolfsburg', 'Mainz 05', 'Gladbach', 'Union Berlin',
                    'Bochum', 'St. Pauli', 'Holstein Kiel'
                ]
            },
            'Ligue 1': { # Франція (18)
                'country': 'France',
                'teams': [
                    'PSG', 'Monaco', 'Brest', 'Lille', 'Nice',
                    'Lyon', 'Lens', 'Marseille', 'Reims', 'Rennes',
                    'Toulouse', 'Montpellier', 'Strasbourg', 'Nantes', 'Le Havre',
                    'Auxerre', 'Angers', 'Saint-Etienne'
                ]
            }
        }

        # Схема позицій: 3 воротаря, 8 захисників, 8 півзахисників, 6 нападників
        POSITIONS = ['GK']*3 + ['DEF']*8 + ['MID']*8 + ['FWD']*6

        print("🌍 Починаємо завантаження актуального сезону...")

        for league_name, data in leagues_data.items():
            league, _ = League.objects.get_or_create(
                name=league_name,
                defaults={'country': data['country'], 'level': 1}
            )
            print(f"🏆 {league_name}...")

            for team_name in data['teams']:
                # --- 1. ЕКОНОМІКА І СИЛА (БЮДЖЕТИ) ---
                if league_name == 'Premier League':
                    base_budget = random.randint(150, 400) * 1000000
                elif team_name in ['Real Madrid', 'Barcelona', 'PSG', 'Bayern Munich', 'Inter Milan', 'Juventus']:
                    base_budget = random.randint(200, 500) * 1000000
                elif team_name in ['Shakhtar Donetsk', 'Dynamo Kyiv']:
                    base_budget = random.randint(50, 80) * 1000000
                elif league_name == 'UPL':
                    base_budget = random.randint(5, 20) * 1000000
                else:
                    base_budget = random.randint(30, 150) * 1000000

                team, created = Team.objects.get_or_create(
                    name=team_name,
                    league=league,
                    defaults={'budget': base_budget}
                )

                # --- 2. ГЕНЕРАЦІЯ СКЛАДУ ---
                # Додаємо гравців, тільки якщо команда пуста
                if team.players.count() == 0:
                    for pos in POSITIONS:
                        # Шанс на генерацію зірки
                        roll = random.randint(1, 100)
                        
                        # ВИЗНАЧЕННЯ РІВНЯ (OVR)
                        if team.budget > 200000000: # Суперклуби (Реал, Сіті)
                            if roll < 20: talent, base_ovr = 9, 84 # Світові зірки
                            elif roll < 60: talent, base_ovr = 8, 80
                            else: talent, base_ovr = 7, 76
                        
                        elif team.budget > 100000000: # Топ ліги (Тоттенхем, Атлетіко)
                            if roll < 10: talent, base_ovr = 9, 82
                            elif roll < 50: talent, base_ovr = 8, 78
                            else: talent, base_ovr = 6, 74

                        elif team_name in ['Shakhtar Donetsk', 'Dynamo Kyiv']: # Гранди УПЛ
                            if roll < 15: talent, base_ovr = 8, 76 # Судаков/Шапаренко
                            elif roll < 60: talent, base_ovr = 7, 72
                            else: talent, base_ovr = 5, 68

                        elif league_name == 'UPL': # Середняки УПЛ
                            if roll < 5: talent, base_ovr = 7, 70 # Зірка команди
                            elif roll < 40: talent, base_ovr = 5, 64
                            else: talent, base_ovr = 3, 58
                        
                        else: # Середняки Європи
                            if roll < 10: talent, base_ovr = 7, 75
                            elif roll < 50: talent, base_ovr = 6, 72
                            else: talent, base_ovr = 5, 69

                        # Варіативність +/- 3 пункти
                        final_ovr = base_ovr + random.randint(-3, 3)
                        if final_ovr > 96: final_ovr = 96

                        p = Player.objects.create(
                            first_name=fake.first_name_male(),
                            last_name=fake.last_name(),
                            team=team,
                            position=pos,
                            birth_date=fake.date_of_birth(minimum_age=17, maximum_age=35),
                            
                            # Розподіл скілів (рівномірно на базі OVR)
                            skill_power=final_ovr + random.randint(-4, 4),
                            skill_speed=final_ovr + random.randint(-4, 4),
                            skill_defending=final_ovr + random.randint(-4, 4),
                            skill_positioning=final_ovr + random.randint(-4, 4),
                            skill_finishing=final_ovr + random.randint(-4, 4),
                            
                            talent=talent,
                            stamina=100,
                            morale=75
                        )
                        p.calculate_market_value()

        print("✅ Актуальні склади сезону 2024/25 успішно створено!")
