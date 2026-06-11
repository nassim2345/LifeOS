"""Logica finanze: aggregati mensili e riepilogo per l'educatore finanziario AI."""
from datetime import date

from database import repositories as repo


def current_month_range():
    today = date.today()
    start = today.replace(day=1).isoformat()
    return start, today.isoformat()


def month_summary(config):
    start, end = current_month_range()
    by_cat = repo.expenses_by_category(start, end)
    total = sum(r["totale"] for r in by_cat)
    budget = config.get("budget_mensile", 0) or 0
    return {
        "by_category": by_cat,
        "total": total,
        "budget": budget,
        "fraction": (total / budget) if budget else 0,
        "over_budget": budget > 0 and total > budget,
    }


def expenses_text_summary():
    """Riepilogo testuale delle spese degli ultimi 30 giorni per il prompt Gemini."""
    rows = repo.get_expenses_range(repo.days_ago(29), repo.today())
    if not rows:
        return "Nessuna spesa registrata negli ultimi 30 giorni."
    by_cat = {}
    for r in rows:
        by_cat.setdefault(r["categoria"], []).append(r)
    lines = []
    for cat, items in sorted(by_cat.items(), key=lambda kv: -sum(i["importo"] for i in kv[1])):
        total = sum(i["importo"] for i in items)
        lines.append(f"- {cat}: {total:.2f}€ in {len(items)} spese")
        for item in items[:5]:
            nota = f" ({item['nota']})" if item["nota"] else ""
            lines.append(f"    · {item['date']}: {item['importo']:.2f}€{nota}")
    lines.append(f"TOTALE 30 giorni: {sum(r['importo'] for r in rows):.2f}€")
    return "\n".join(lines)
