from django.core.management.base import BaseCommand
from core.models import Match, Player, Team, PlayerSeasonHistory
from django.core.management import call_command

class Command(BaseCommand):
    help = 'ПРИМУСОВЕ очищення сезону (видаляє всі матчі та скидає гравців)'

    def handle(self, *args, **kwargs):
        print("☢️ ПОЧАТОК ПРИМУСОВОГО СКИДАННЯ...")

        # 1. Видаляємо ВСІ матчі (це очистить таблицю)
        deleted_count, _ = Match.objects.all().delete()
        print(f"🗑️ Видалено {deleted_count} матчів з історії.")

        # 2. Скидаємо статистику гравців
        print("🔄 Онулення статистики гравців...")
        players = Player.objects.all()
        for p in players:
            p.matches_played = 0
            p.goals_scored = 0
            p.stamina = 100
            p.morale = 75
            p.morale_history = []
        
        Player.objects.bulk_update(players, ['matches_played', 'goals_scored', 'stamina', 'morale', 'morale_history'])
        print(f"✅ Оновлено {players.count()} гравців.")

        # 3. Генеруємо новий календар
        print("📅 Створення нового календаря...")
        call_command('create_schedule')

        print("🎉 УСПІХ! Сезон повністю перезавантажено.")
