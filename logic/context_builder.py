"""Costruisce il contesto degli ultimi 7 giorni per l'AI Coach.

REGOLA NON NEGOZIABILE: le Esperienze Gastronomiche (food_experiences)
non vengono MAI incluse in questo contesto.
"""
from database import repositories as repo
from logic import hormones as hormones_logic
from logic import scoring


def build_context(config):
    start, end = repo.days_ago(6), repo.today()
    lines = []

    nome = config.get("nome_utente") or "l'utente"
    profile_bits = [nome]
    if config.get("eta"):
        profile_bits.append(f"{config['eta']} anni")
    if config.get("altezza_cm"):
        profile_bits.append(f"{config['altezza_cm']:g}cm")
    if config.get("peso_kg"):
        profile_bits.append(f"{config['peso_kg']:g}kg")
    if (config.get("occupazione") or "").strip():
        profile_bits.append(config["occupazione"])
    lines.append(f"Profilo: {', '.join(profile_bits)}. "
                 f"Obiettivo: {config.get('obiettivo_calorico', '?')} kcal e "
                 f"{config.get('obiettivo_proteine', '?')}g proteine al giorno.")

    # Nutrizione
    lines.append("\n== NUTRIZIONE (totali giornalieri) ==")
    nutrition = repo.nutrition_totals_by_day(start, end)
    if nutrition:
        goal = config.get("obiettivo_calorico", 3100) or 3100
        for r in nutrition:
            delta = (r["calorie"] or 0) - goal
            lines.append(f"{r['date']}: {r['calorie']:.0f} kcal ({delta:+.0f} vs obiettivo), "
                         f"proteine {r['proteine']:.0f}g, zinco {r['zinco']:.0f}mg, "
                         f"vit.D {r['vitamina_d']:.0f}mcg, magnesio {r['magnesio']:.0f}mg")
        if hormones_logic.chronic_deficit(config):
            lines.append("ATTENZIONE: deficit calorico cronico in corso.")
    else:
        lines.append("Nessun pasto registrato.")

    # Sonno
    lines.append("\n== SONNO ==")
    sleep = repo.get_sleep_range(start, end)
    if sleep:
        for r in sleep:
            lines.append(f"{r['date']}: {r['durata_min']/60:.1f}h, qualità {r['qualita']}/10"
                         + (f", note: {r['note']}" if r["note"] else ""))
    else:
        lines.append("Nessuna notte registrata.")

    # Umore
    lines.append("\n== UMORE / ENERGIA / STRESS ==")
    moods = repo.get_mood_range(start, end)
    if moods:
        for m in moods:
            lines.append(f"{m['date']} {m['momento']}: umore {m['umore']}, energia {m['energia']}, "
                         f"stress {m['stress']}" + (f" — {m['nota']}" if m["nota"] else ""))
    else:
        lines.append("Nessun check-in.")

    # Routine
    lines.append("\n== ROUTINE ==")
    routine = repo.routine_log_range(start, end)
    done = [e for e in routine if e["completato"]]
    if done:
        for e in done:
            orario = f" ({e['ora_inizio']}-{e['ora_fine']})" if e["ora_inizio"] and e["ora_fine"] else ""
            lines.append(f"{e['date']}: {e['nome']}{orario}" + (f" — {e['note']}" if e["note"] else ""))
        hours = repo.routine_hours_by_category(start, end)
        if hours:
            lines.append("Ore per categoria: " + ", ".join(f"{c}: {h:.1f}h" for c, h in hours.items()))
    else:
        lines.append("Nessuna attività completata.")

    # Journal cognitivo (incluso per collegare mente e corpo)
    lines.append("\n== JOURNAL COGNITIVO ==")
    journal = repo.get_journal_range(start, end)
    if journal:
        for j in journal:
            if j["imparato"]:
                lines.append(f"{j['date']} — imparato: {j['imparato']}")
            if j["errore_ragionamento"]:
                lines.append(f"{j['date']} — errore di ragionamento: {j['errore_ragionamento']}")
            if j["domanda_aperta"]:
                lines.append(f"{j['date']} — domanda aperta: {j['domanda_aperta']}")
            if j["esplorazione"]:
                lines.append(f"{j['date']} — in esplorazione: {j['esplorazione']}")
    else:
        lines.append("Nessuna voce.")

    # Stime ormonali
    lines.append("\n== STIME ORMONALI (indici 0-100, non clinici) ==")
    estimates = hormones_logic.estimate_range(7, config)
    if estimates:
        for e in estimates:
            lines.append(f"{e['date']}: T {e['testosterone']:.0f}, DHT {e['dht']:.0f}, "
                         f"cortisolo {e['cortisolo']:.0f}")
    else:
        lines.append("Dati insufficienti.")

    # Finanze (sintesi)
    lines.append("\n== FINANZE (ultimi 7 giorni) ==")
    expenses = repo.get_expenses_range(start, end)
    if expenses:
        total = sum(e["importo"] for e in expenses)
        lines.append(f"Totale: {total:.2f}€ in {len(expenses)} spese.")
    else:
        lines.append("Nessuna spesa.")

    # Punteggi giornalieri
    lines.append("\n== PUNTEGGIO GIORNALIERO COMPOSITO ==")
    for i in range(6, -1, -1):
        day = repo.days_ago(i)
        lines.append(f"{day}: {scoring.daily_score(day, config)['score']}/100")

    return "\n".join(lines)
