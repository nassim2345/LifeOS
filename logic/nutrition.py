"""Logica nutrizionale: progressi, surplus/deficit, rapporto proteine/peso."""
from database import repositories as repo

CALORIE_ALERT_THRESHOLD = 2800


def today_summary(config):
    """Riepilogo del giorno corrente per la dashboard nutrizionale."""
    totals = repo.daily_nutrition_totals(repo.today())
    goal_cal = config.get("obiettivo_calorico", 3100) or 3100
    goal_prot = config.get("obiettivo_proteine", 150) or 150
    peso = config.get("peso_kg", 0) or 0
    return {
        "totals": totals,
        "goal_cal": goal_cal,
        "goal_prot": goal_prot,
        "cal_fraction": totals["calorie"] / goal_cal if goal_cal else 0,
        "prot_fraction": totals["proteine"] / goal_prot if goal_prot else 0,
        "under_alert": totals["calorie"] < CALORIE_ALERT_THRESHOLD,
        "prot_per_kg": (totals["proteine"] / peso) if peso else 0,
    }


def weekly_surplus(config):
    """Surplus/deficit giornaliero e cumulativo degli ultimi 7 giorni.

    Ritorna lista di dict: {date, calorie, delta, cumulativo}.
    I giorni senza pasti registrati sono esclusi (nessun dato ≠ digiuno).
    """
    goal_cal = config.get("obiettivo_calorico", 3100) or 3100
    rows = repo.nutrition_totals_by_day(repo.days_ago(6), repo.today())
    result = []
    cumulative = 0.0
    for row in rows:
        delta = (row["calorie"] or 0) - goal_cal
        cumulative += delta
        result.append({
            "date": row["date"],
            "calorie": row["calorie"] or 0,
            "delta": delta,
            "cumulativo": cumulative,
        })
    return result
