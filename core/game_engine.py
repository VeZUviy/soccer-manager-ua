import random

def get_effective_skill(player, skill_value):
    """
    Рахує реальний скіл гравця прямо зараз, враховуючи Втому та Мораль.
    """
    # 1. ВПЛИВ ВТОМИ (Stamina)
    # 100% стаміни = 1.0 (100% сили)
    # 50% стаміни = 0.75 (75% сили)
    # 0% стаміни = 0.5 (50% сили)
    stamina_factor = 0.5 + (player.stamina / 200)

    # 2. ВПЛИВ МОРАЛІ (Form)
    # 100 моралі = 1.1 (Бонус +10%)
    # 50 моралі = 1.0 (Норма)
    # 0 моралі = 0.9 (Штраф -10%)
    morale_factor = 1 + ((player.morale - 50) / 500)

    # Фінальна формула
    effective_value = skill_value * stamina_factor * morale_factor
    return effective_value

def get_effective_overall(player):
    """Повертає загальний рейтинг з урахуванням форми для сортування"""
    return get_effective_skill(player, player.overall)

def get_starting_eleven(team):
    """
    Автоматично підбирає склад, дивлячись на ПОТОЧНУ форму та втому.
    Втомлені зірки можуть сісти на лавку!
    """
    players = list(team.players.all())
    
    # Сортуємо гравців не за "паперовим" рейтингом, а за ефективним (прямо зараз)
    # Тобто свіжий юніор може витіснити втомленого ветерана
    players.sort(key=lambda p: get_effective_overall(p), reverse=True)
    
    squad = []
    
    # 1. Воротар (Беремо найкращого доступного GK)
    gks = [p for p in players if p.position == 'GK']
    if gks:
        squad.append(gks[0])
    
    # 2. Польові гравці (Заповнюємо схему 4-4-2)
    defs = [p for p in players if p.position == 'DEF' and p not in squad][:4]
    mids = [p for p in players if p.position == 'MID' and p not in squad][:4]
    fwds = [p for p in players if p.position == 'FWD' and p not in squad][:2]
    
    squad.extend(defs + mids + fwds)

    # Добиваємо до 11, якщо не вистачило профільних (червоні картки, травми, продаж)
    if len(squad) < 11:
        needed = 11 - len(squad)
        others = [p for p in players if p not in squad][:needed]
        squad.extend(others)
        
    return squad

def get_squad_stats(squad):
    """Рахує силу ліній на основі ЕФЕКТИВНИХ скілів"""
    gks = [p for p in squad if p.position == 'GK']
    defs = [p for p in squad if p.position == 'DEF']
    mids = [p for p in squad if p.position == 'MID']
    fwds = [p for p in squad if p.position == 'FWD']

    stats = {
        'GK': sum(get_effective_skill(p, p.skill_power) for p in gks) / len(gks) if gks else 50,
        'DEF': sum(get_effective_skill(p, p.skill_defending) for p in defs) / len(defs) if defs else 50,
        'MID': sum(get_effective_skill(p, p.skill_positioning) for p in mids) / len(mids) if mids else 50,
        'FWD': sum(get_effective_skill(p, p.skill_finishing) for p in fwds) / len(fwds) if fwds else 50,
    }
    return stats

def simulate_match(match):
    home = match.home_team
    away = match.away_team

    # 1. Автоматичний підбір "живих" гравців
    squad_h = get_starting_eleven(home)
    squad_a = get_starting_eleven(away)

    s_home = get_squad_stats(squad_h)
    s_away = get_squad_stats(squad_a)

    # 2. Гра (Володіння)
    mid_control_h = s_home['MID'] * 1.05
    mid_control_a = s_away['MID']
    total_control = mid_control_h + mid_control_a
    if total_control == 0: total_control = 1
    possession_h = mid_control_h / total_control 

    log = []
    score_h = 0
    score_a = 0
    total_chances = random.randint(8, 14)

    # 3. Симуляція моментів
    for _ in range(total_chances):
        minute = random.randint(1, 90)
        
        if random.random() < possession_h:
            attacker_squad = squad_h
            defender_squad = squad_a
            att_stats = s_home
            def_stats = s_away
            is_home_att = True
        else:
            attacker_squad = squad_a
            defender_squad = squad_h
            att_stats = s_away
            def_stats = s_home
            is_home_att = False

        attack_power = att_stats['FWD']
        defense_power = (def_stats['DEF'] + def_stats['GK']) / 2
        diff = attack_power - defense_power
        
        goal_chance = 15 + (diff * 1.5)
        goal_chance = max(2, min(80, goal_chance)) # Трохи підняли стелю до 80%
        
        roll = random.uniform(0, 100)

        if roll < goal_chance:
            if is_home_att: score_h += 1
            else: score_a += 1
            
            # Автор голу
            scorers = [p for p in attacker_squad if p.position in ['FWD', 'MID']]
            if not scorers: scorers = attacker_squad
            
            scorer = random.choice(scorers)
            scorer.goals_scored += 1
            
            # Гол сильно піднімає мораль!
            scorer.morale = min(100, scorer.morale + 5)
            scorer.save()
            
            log.append(f"⚽ {minute}' ГОЛ! {scorer.last_name}!")
        elif roll < goal_chance + 20:
             # Сейв
             gk = [p for p in defender_squad if p.position == 'GK']
             gk_name = gk[0].last_name if gk else "Воротар"
             log.append(f"🧤 {minute}' Сейв! {gk_name} тягне!")

    match.home_score = score_h
    match.away_score = score_a
    match.is_played = True
    match.match_log = sorted(log, key=lambda x: int(x.split("'")[0].split(" ")[1]))
    match.save()
    
    # --- 4. ПІСЛЯМАТЧЕВЕ ОНОВЛЕННЯ (Втома і Мораль) ---
    
    # Визначаємо переможця для моралі
    winner = None
    if score_h > score_a: winner = 'home'
    elif score_a > score_h: winner = 'away'

    # Оновлення домашньої команди
    update_team_after_match(home, squad_h, winner == 'home', winner == 'away')
    
    # Оновлення гостей
    update_team_after_match(away, squad_a, winner == 'away', winner == 'home')
    
    return f"{home.name} {score_h}:{score_a} {away.name}"

def update_team_after_match(team, squad, is_winner, is_loser):
    """Оновлює втому та мораль всій команді"""
    
    # Ті, хто грав: Втомлюються, мораль залежить від результату
    for p in squad:
        p.matches_played += 1
        
        # Втома: -5..-10 за матч
        fatigue_hit = random.randint(5, 10)
        p.stamina = max(0, p.stamina - fatigue_hit)
        
        # Мораль
        if is_winner:
            p.morale = min(100, p.morale + 2) # Перемога надихає
        elif is_loser:
            p.morale = max(0, p.morale - 3)   # Поразка пригнічує
            
        # Додаємо точку в графік
        if p.morale_history is None: p.morale_history = []
        p.morale_history.append(p.morale) # Додаємо поточне значення
        
        p.save()
    # Ті, хто відпочивав: Відновлюються
    reserves = team.players.exclude(id__in=[p.id for p in squad])
    for p in reserves:
        # Відновлення: +10..+15
        p.stamina = min(100, p.stamina + 15)
        
        # Запасні трохи сумують, якщо команда програє, але не так сильно
        if is_loser:
            p.morale = max(0, p.morale - 1)
            
        p.save()
