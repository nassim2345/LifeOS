"""Punteggio giornaliero composito, confronti settimanali, heatmap, alert, record."""
from datetime import date, timedelta

from database import repositories as repo

# (chiave, etichetta, peso)
COMPONENTS = [
    ("calorie", "Surplus calorico", 25),
    ("proteine", "Proteine", 15),
    ("sonno", "Sonno", 20),
    ("umore", "Umore", 10),
    ("energia", "Energia", 10),
    ("routine", "Routine", 20),
]


def daily_score(day, config):
    """Punteggio 0-100 con breakdown. Componenti senza dati valgono 0."""
    goal_cal = config.get("obiettivo_calorico", 3100) or 3100
    goal_prot = config.get("obiettivo_proteine", 150) or 150

    nutrition = repo.daily_nutrition_totals(day)
    fractions = {
        "calorie": min(1.0, nutrition["calorie"] / goal_cal) if goal_cal else 0,
        "proteine": min(1.0, nutrition["proteine"] / goal_prot) if goal_prot else 0,
    }

    sleep = repo.get_sleep(day)
    if sleep:
        hours = sleep["durata_min"] / 60
        # 5h → 0, 7.5h+ → 1
        fractions["sonno"] = max(0.0, min(1.0, (hours - 5) / 2.5))
    else:
        fractions["sonno"] = 0

    moods = repo.get_mood_range(day, day)
    if moods:
        fractions["umore"] = sum(m["umore"] for m in moods) / len(moods) / 10
        fractions["energia"] = sum(m["energia"] for m in moods) / len(moods) / 10
    else:
        fractions["umore"] = fractions["energia"] = 0

    log = repo.get_routine_log(day)
    n_activities = max(1, len(repo.get_activities()))
    fractions["routine"] = min(1.0, sum(1 for e in log if e["completato"]) / n_activities)

    breakdown = []
    total = 0.0
    for key, label, weight in COMPONENTS:
        points = fractions[key] * weight
        total += points
        breakdown.append({"key": key, "label": label, "fraction": fractions[key],
                          "points": points, "weight": weight})
    return {"score": round(total), "breakdown": breakdown}


def _week_days(offset_weeks=0):
    """Lista date ISO della settimana corrente (offset 0) o precedente (offset 1)."""
    today = date.today()
    monday = today - timedelta(days=today.weekday()) - timedelta(weeks=offset_weeks)
    return [(monday + timedelta(days=i)).isoformat() for i in range(7)]


def _avg(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else 0


def week_metrics(offset_weeks, config):
    """Metriche medie di una settimana (0=corrente, 1=precedente)."""
    days = _week_days(offset_weeks)
    start, end = days[0], days[-1]

    nutrition = {r["date"]: r for r in repo.nutrition_totals_by_day(start, end)}
    sleep = repo.get_sleep_range(start, end)
    moods = repo.get_mood_range(start, end)
    routine = repo.routine_log_range(start, end)
    n_activities = max(1, len(repo.get_activities()))
    routine_by_day = {}
    for e in routine:
        if e["completato"]:
            routine_by_day[e["date"]] = routine_by_day.get(e["date"], 0) + 1

    scores = [daily_score(d, config)["score"] for d in days if d <= repo.today()]
    return {
        "Calorie (kcal)": _avg([nutrition[d]["calorie"] for d in nutrition]),
        "Proteine (g)": _avg([nutrition[d]["proteine"] for d in nutrition]),
        "Sonno (h)": _avg([r["durata_min"] / 60 for r in sleep]),
        "Umore": _avg([m["umore"] for m in moods]),
        "Energia": _avg([m["energia"] for m in moods]),
        "Routine (%)": _avg([min(1.0, v / n_activities) * 100 for v in routine_by_day.values()]),
        "Punteggio": _avg(scores),
    }


def month_heatmap_data():
    """Heatmap consistenza routine: {date: frazione completamento} per il mese corrente."""
    today = date.today()
    first = today.replace(day=1)
    n_activities = max(1, len(repo.get_activities()))
    rows = repo.routine_log_range(first.isoformat(), today.isoformat())
    by_day = {}
    for e in rows:
        if e["completato"]:
            by_day[e["date"]] = by_day.get(e["date"], 0) + 1
    return {d: min(1.0, v / n_activities) for d, v in by_day.items()}, first, today


def smart_alerts(config):
    """Alert intelligenti sugli ultimi 7 giorni."""
    alerts = []
    goal_cal = config.get("obiettivo_calorico", 3100) or 3100

    nutrition = repo.nutrition_totals_by_day(repo.days_ago(6), repo.today())
    under = [r for r in nutrition if (r["calorie"] or 0) < goal_cal]
    if len(under) >= 3:
        alerts.append((f"{len(under)} giorni sotto obiettivo calorico negli ultimi 7.", "critico"))

    sleep = repo.get_sleep_range(repo.days_ago(6), repo.today())
    if sleep:
        avg_h = sum(r["durata_min"] for r in sleep) / len(sleep) / 60
        if avg_h < 7:
            alerts.append((f"Sonno medio sotto 7h questa settimana ({avg_h:.1f}h).", "critico"))

    moods = repo.get_mood_range(repo.days_ago(6), repo.today())
    if moods:
        avg_stress = sum(m["stress"] for m in moods) / len(moods)
        if avg_stress >= 7:
            alerts.append((f"Stress medio alto questa settimana ({avg_stress:.1f}/10).", "critico"))
        avg_energy = sum(m["energia"] for m in moods) / len(moods)
        if avg_energy <= 4:
            alerts.append((f"Energia media bassa ({avg_energy:.1f}/10) — guarda sonno e calorie.", "neutro"))

    from logic.finance import month_summary
    fin = month_summary(config)
    if fin["over_budget"]:
        alerts.append(("Budget mensile superato.", "critico"))
    return alerts


def personal_records(config):
    """Record personali su tutti i dati storici."""
    records = []
    best_cal = repo._row("SELECT date, SUM(calorie) c FROM meals GROUP BY date ORDER BY c DESC LIMIT 1")
    if best_cal and best_cal["c"]:
        records.append(("Giorno con più calorie", f"{best_cal['c']:.0f} kcal — {best_cal['date']}"))
    best_prot = repo._row("SELECT date, SUM(proteine) p FROM meals GROUP BY date ORDER BY p DESC LIMIT 1")
    if best_prot and best_prot["p"]:
        records.append(("Giorno con più proteine", f"{best_prot['p']:.0f} g — {best_prot['date']}"))
    best_sleep = repo._row("SELECT date, durata_min FROM sleep_log ORDER BY durata_min DESC LIMIT 1")
    if best_sleep:
        h, m = divmod(best_sleep["durata_min"], 60)
        records.append(("Notte più lunga", f"{h}h {m:02d}m — {best_sleep['date']}"))

    # streak routine: giorni consecutivi con almeno 1 attività completata
    days_done = {r["date"] for r in repo._rows(
        "SELECT DISTINCT date FROM routine_log WHERE completato = 1")}
    if days_done:
        best_streak = streak = 0
        d = min(date.fromisoformat(x) for x in days_done)
        end = date.today()
        while d <= end:
            if d.isoformat() in days_done:
                streak += 1
                best_streak = max(best_streak, streak)
            else:
                streak = 0
            d += timedelta(days=1)
        records.append(("Streak routine più lunga", f"{best_streak} giorni"))

    # miglior punteggio degli ultimi 30 giorni (oltre diventa lento inutilmente)
    best_score, best_day = 0, None
    for i in range(30):
        day = repo.days_ago(i)
        s = daily_score(day, config)["score"]
        if s > best_score:
            best_score, best_day = s, day
    if best_day:
        records.append(("Miglior punteggio (30gg)", f"{best_score}/100 — {best_day}"))
    return records
