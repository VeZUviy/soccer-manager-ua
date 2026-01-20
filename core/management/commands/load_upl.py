import random
from django.core.management.base import BaseCommand
from core.models import League, Team, Player
from django.utils import timezone

class Command(BaseCommand):
    help = 'Повне перезавантаження УПЛ з генерацією нових скілів'

    def handle(self, *args, **kwargs):
        self.stdout.write("⚠️ Починаємо повне перезавантаження ліги...")

        # 1. ОЧИЩЕННЯ
        Player.objects.all().delete()
        Team.objects.all().delete()
        League.objects.all().delete()
        
        self.stdout.write("🗑️ Старі дані видалено.")

        # 2. СТВОРЕННЯ ЛІГИ
        upl = League.objects.create(name='UPL', country='Ukraine', level=1)

        # 3. СПИСОК КОМАНД (Назва, Рейтинг сили, Бюджет млн)
        teams_data = [
            ("Shakhtar Donetsk", 88, 50),
            ("Dynamo Kyiv", 86, 40),
            ("Kryvbas", 78, 15),
            ("Polissya", 77, 20),
            ("Rukh Lviv", 76, 12),
            ("Zorya Luhansk", 74, 10),
            ("LNZ Cherkasy", 72, 8),
            ("Vorskla Poltava", 71, 9),
            ("Oleksandriya", 71, 9),
            ("Kolos Kovalivka", 70, 8),
            ("Chornomorets", 69, 7),
            ("Karpaty Lviv", 68, 10),
            ("Veres Rivne", 67, 5),
            ("Obolon Kyiv", 66, 4),
            ("Inhulets", 65, 3),
            ("Livyi Bereg", 64, 3),
        ]

        # База імен
        first_names = [
            "Andriy", "Oleksandr", "Dmytro", "Ivan", "Serhiy", "Vitaliy", "Denys", 
            "Artem", "Vladyslav", "Mykola", "Yuriy", "Bohdan", "Maksym", "Roman",
            "Nazar", "Taras", "Ihor", "Pavlo", "Kyrylo", "Oleh", "Yaroslav"
        ]
        
        last_names = [
            "Shevchenko", "Boyko", "Kovalenko", "Bondar", "Tkachenko", "Kravchuk",
            "Koval", "Oliynyk", "Shevchuk", "Polishchuk", "Bondarenko", "Marchenko",
            "Lysenko", "Tkachuk", "Moroz", "Petrenko", "Rudenko", "Savchenko",
            "Sydorenko", "Pavlenko", "Melnyk", "Symonenko", "Kulish"
        ]

        # 4. ГЕНЕРАЦІЯ
        for t_name, strength, budget_mln in teams_data:
            
            # Створюємо команду
            team = Team.objects.create(
                name=t_name, 
                league=upl, 
                budget=budget_mln * 1000000,
                stadium_level=int(strength / 10),
                training_level=int(strength / 10)
            )
            
            self.stdout.write(f"Створено: {team.name} (Сила: {strength})")

            # Структура складу
            squad_structure = [('GK', 3), ('DEF', 7), ('MID', 9), ('FWD', 4)]
            
            for pos, count in squad_structure:
                for _ in range(count):
                    f_name = random.choice(first_names)
                    l_name = random.choice(last_names)
                    
                    # Розрахунок скілів (База = сила команди)
                    base = strength + random.randint(-10, 5)
                    
                    # Логіка розподілу для позицій
                    if pos == 'GK':
                        power = base + 5       # Рефлекси
                        speed = base + 5       # Реакція
                        defn = base            # Вихід
                        pos_sk = base          # Позиція
                        fin = base - 10        # Винос
                    elif pos == 'DEF':
                        power = base + 5       # Сила
                        speed = base - 5       # Швидкість
                        defn = base + 10       # Відбір
                        pos_sk = base + 5      # Позиція
                        fin = base - 20        # Удар
                    elif pos == 'MID':
                        power = base           # Сила
                        speed = base           # Швидкість
                        defn = base            # Відбір
                        pos_sk = base + 5      # Позиція
                        fin = base + 5         # Удар
                    elif pos == 'FWD':
                        power = base           # Сила
                        speed = base + 5       # Швидкість
                        defn = base - 15       # Відбір
                        pos_sk = base + 5      # Позиція
                        fin = base + 15        # Удар
                    
                    # Вік
                    age_random = random.randint(17, 36)
                    birth_year = timezone.now().year - age_random
                    
                    Player.objects.create(
                        first_name=f_name,
                        last_name=l_name,
                        team=team,
                        position=pos,
                        birth_date=timezone.datetime(birth_year, 1, 1).date(),
                        # Нові скіли
                        skill_power=max(1, min(99, power)),
                        skill_speed=max(1, min(99, speed)),
                        skill_defending=max(1, min(99, defn)),
                        skill_positioning=max(1, min(99, pos_sk)),
                        skill_finishing=max(1, min(99, fin)),
                        
                        stamina=random.randint(70, 100),
                        market_value=base * 15000 
                    )

        self.stdout.write(self.style.SUCCESS('✅ УСПІХ: Ліга перезавантажена з новими скілами!'))
