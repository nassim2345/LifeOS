"""Stima indicativa NON clinica di testosterone, DHT e cortisolo.

Indici relativi 0-100 (50 = neutro) calcolati da: micronutrienti della dieta,
surplus/deficit calorico, sonno, esercizio, stress. Non sono valori ematici:
servono solo a visualizzare la direzione in cui le abitudini stanno spingendo.
"""
from database import repositories as repo


def _clamp(value, low=0, high=100):
    return max(low, min(high, value))


def daily_estimate(day, config):
    """Stima per un singolo giorno. Ritorna dict con punteggi e fattori, o None se non ci sono dati."""
    nutrition = repo.daily_nutrition_totals(day)
    sleep = repo.get_sleep(day)
    moods = [m for m in repo.get_mood_range(day, day)]
    exercise_hours = repo.routine_hours_by_category(day, day).get("esercizio", 0)

    has_data = nutrition["calorie"] > 0 or sleep or moods or exercise_hours > 0
    if not has_data:
        return None

    goal_cal = config.get("obiettivo_calorico", 3100) or 3100
    peso = config.get("peso_kg", 59) or 59
    factors = []

    t_score = 50.0
    c_score = 50.0

    # --- bilancio calorico
    if nutrition["calorie"] > 0:
        delta = nutrition["calorie"] - goal_cal
        if delta >= 0:
            bonus = min(15, delta / 40)
            t_score += bonus
            c_score -= min(8, delta / 80)
            factors.append(("Surplus calorico", f"+{delta:.0f} kcal", "buono"))
        else:
            malus = min(25, -delta / 30)
            t_score -= malus
            c_score += min(15, -delta / 50)
            factors.append(("Deficit calorico", f"{delta:.0f} kcal", "critico" if -delta > 300 else "neutro"))

        # micronutrienti chiave
        if nutrition["zinco"] >= 11:
            t_score += 5
            factors.append(("Zinco", f"{nutrition['zinco']:.0f} mg", "buono"))
        if nutrition["vitamina_d"] >= 15:
            t_score += 5
            factors.append(("Vitamina D", f"{nutrition['vitamina_d']:.0f} mcg", "buono"))
        if nutrition["magnesio"] >= 350:
            t_score += 4
            factors.append(("Magnesio", f"{nutrition['magnesio']:.0f} mg", "buono"))
        if nutrition["grassi"] >= 0.8 * peso:
            t_score += 4
            factors.append(("Grassi adeguati", f"{nutrition['grassi']:.0f} g", "buono"))

    # --- sonno
    if sleep:
        hours = sleep["durata_min"] / 60
        if hours >= 7.5:
            t_score += 10
            c_score -= 8
            factors.append(("Sonno", f"{hours:.1f} h", "buono"))
        elif hours >= 6.5:
            t_score += 3
            factors.append(("Sonno", f"{hours:.1f} h", "neutro"))
        else:
            t_score -= 12
            c_score += 12
            factors.append(("Sonno insufficiente", f"{hours:.1f} h", "critico"))

    # --- esercizio
    if exercise_hours > 0:
        if exercise_hours <= 1.5:
            t_score += 8
            factors.append(("Esercizio", f"{exercise_hours:.1f} h", "buono"))
        elif exercise_hours <= 2.5:
            t_score += 4
            c_score += 4
            factors.append(("Esercizio abbondante", f"{exercise_hours:.1f} h", "neutro"))
        else:
            t_score -= 3
            c_score += 10
            factors.append(("Possibile overtraining", f"{exercise_hours:.1f} h", "critico"))

    # --- stress
    if moods:
        stress = sum(m["stress"] for m in moods) / len(moods)
        c_score += (stress - 5) * 4
        if stress >= 7:
            t_score -= 8
            factors.append(("Stress alto", f"{stress:.0f}/10", "critico"))
        elif stress <= 3:
            factors.append(("Stress basso", f"{stress:.0f}/10", "buono"))

    t_score = _clamp(t_score)
    c_score = _clamp(c_score)
    # DHT: derivato dal testosterone, leggermente potenziato dall'allenamento intenso
    dht_score = _clamp(t_score * 0.92 + (5 if 0 < exercise_hours <= 2.5 else 0))

    return {"date": day, "testosterone": round(t_score, 1), "dht": round(dht_score, 1),
            "cortisolo": round(c_score, 1), "factors": factors}


def estimate_range(days, config):
    """Stime per gli ultimi `days` giorni (solo giorni con dati)."""
    result = []
    for i in range(days - 1, -1, -1):
        est = daily_estimate(repo.days_ago(i), config)
        if est:
            result.append(est)
    return result


def chronic_deficit(config, window=7, threshold=300, min_days=4):
    """True se negli ultimi `window` giorni ci sono >= min_days giorni in deficit > threshold."""
    goal_cal = config.get("obiettivo_calorico", 3100) or 3100
    rows = repo.nutrition_totals_by_day(repo.days_ago(window - 1), repo.today())
    deficit_days = sum(1 for r in rows if (r["calorie"] or 0) < goal_cal - threshold)
    return deficit_days >= min_days


CHRONIC_DEFICIT_ALERT = ("Deficit calorico prolungato — impatto diretto su testosterone, "
                         "priorità assoluta mangiare di più.")
