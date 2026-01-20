import random
from django.core.management.base import BaseCommand
from core.models import Player

class Command(BaseCommand):
    help = 'Генерує таланти та перераховує вартість для всіх гравців'

    def handle(self, *args, **kwargs):
        players = Player.objects.all()
        count = 0
        
        for p in players:
            # 1. Генерація таланту
            # Шанси: 1-3 (30%), 4-6 (50%), 7-8 (15%), 9 (5%)
            roll = random.randint(1, 100)
            
            if roll <= 30:
                p.talent = random.randint(1, 3)
            elif roll <= 80:
                p.talent = random.randint(4, 6)
            elif roll <= 95:
                p.talent = random.randint(7, 8)
            else:
                p.talent = 9
            
            # Якщо гравець має високий OVR (>80), він не може бути бездарним
            if p.overall > 80 and p.talent < 5:
                p.talent = random.randint(5, 8)
                
            # 2. Перерахунок вартості
            p.calculate_market_value()
            count += 1
            
        print(f"✅ Оновлено {count} гравців: таланти роздані, ціни перераховані.")
