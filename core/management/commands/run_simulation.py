import time
from django.core.management.base import BaseCommand
from core.models import Match
from core.game_engine import simulate_match

class Command(BaseCommand):
    help = 'Запускає режим авто-симуляції сезону (тур кожні 10 сек)'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING("🚀 ЗАПУСК АВТО-СЕЗОНУ... (Натисніть Ctrl+C щоб зупинити)"))

        while True:
            # 1. Шукаємо наступні незіграні матчі
            unplayed = Match.objects.filter(is_played=False).order_by('date_time')
            
            if not unplayed.exists():
                self.stdout.write(self.style.SUCCESS("🏆 СЕЗОН ЗАВЕРШЕНО!"))
                break
            
            # 2. Визначаємо дату найближчого туру
            # Беремо перший матч і дізнаємось його дату
            next_match = unplayed.first()
            tour_date = next_match.date_time.date()
            
            self.stdout.write(f"⏳ Підготовка до туру: {tour_date}...")
            
            # 3. Вибираємо ВСІ матчі цього дня (зазвичай 8 ігор)
            # Використовуємо фільтр __date, щоб ігнорувати години/хвилини
            tour_matches = unplayed.filter(date_time__date=tour_date)
            
            count = tour_matches.count()
            self.stdout.write(f"🎮 Граємо {count} матчів...")

            # 4. Граємо!
            results = []
            for match in tour_matches:
                res = simulate_match(match)
                results.append(res)
            
            # Виводимо пару результатів для краси в консоль
            print(f"   ➤ {results[0]}")
            print(f"   ➤ {results[1]} ... та інші.")

            self.stdout.write(self.style.SUCCESS(f"✅ Тур {tour_date} зіграно."))
            
            # 5. Пауза 10 секунд перед наступним туром
            self.stdout.write("💤 Перерва 10 секунд...\n")
            time.sleep(10)
