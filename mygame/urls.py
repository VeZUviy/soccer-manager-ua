from django.contrib import admin
from django.urls import path
# Ми прибрали play_match_web зі списку імпортів
from core.views import (
    dashboard, calendar_view, league_table, manage_squad,
    match_detail, play_next_tour, team_detail,
    sell_player, transfer_market, buy_player,
    register, login_view, logout_view, select_team,
    start_new_season, player_profile
)

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # --- ГОЛОВНА ТА ІНФО ---
    path('', dashboard, name='home'), 
    path('table/', league_table, name='league_table'),
    path('table/<int:league_id>/', league_table, name='league_table_detail'),
    path('calendar/', calendar_view, name='calendar'),
    path('market/', transfer_market, name='market'),
    path('squad/', manage_squad, name='manage_squad'),

    # --- ГРА ---
    path('match/<int:match_id>/', match_detail, name='match_detail'),
    path('team/<int:team_id>/', team_detail, name='team_detail'),
    path('player/<int:player_id>/', player_profile, name='player_profile'),
    path('squad/', manage_squad, name='manage_squad'),
    
    # --- ДІЇ ---
    path('play-tour/', play_next_tour, name='play_tour'), # Використовуємо нову функцію
    path('new-season/', start_new_season, name='new_season'),
    path('sell/<int:player_id>/', sell_player, name='sell_player'),
    path('buy/<int:player_id>/', buy_player, name='buy_player'),
    
    # --- АВТОРИЗАЦІЯ ---
    path('register/', register, name='register'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('select-team/', select_team, name='select_team'),
]
