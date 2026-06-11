"""CRUD per ogni tabella. Tutte le date sono stringhe ISO 'YYYY-MM-DD'."""
from datetime import date, datetime, timedelta

from database.db import get_connection


def _rows(query, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(query, params).fetchall()]
    finally:
        conn.close()


def _row(query, params=()):
    conn = get_connection()
    try:
        r = conn.execute(query, params).fetchone()
        return dict(r) if r else None
    finally:
        conn.close()


def _exec(query, params=()):
    conn = get_connection()
    try:
        cur = conn.execute(query, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def today():
    return date.today().isoformat()


def days_ago(n):
    return (date.today() - timedelta(days=n)).isoformat()


def now_iso():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- NUTRIZIONE

def add_meal(data):
    return _exec(
        """INSERT INTO meals (date, time, nome, quantita, calorie, proteine, grassi,
           carboidrati, zinco, vitamina_d, magnesio, grassi_saturi, omega3, contesto, qualita)
           VALUES (:date, :time, :nome, :quantita, :calorie, :proteine, :grassi,
           :carboidrati, :zinco, :vitamina_d, :magnesio, :grassi_saturi, :omega3, :contesto, :qualita)""",
        data,
    )


def get_meals(day):
    return _rows("SELECT * FROM meals WHERE date = ? ORDER BY time", (day,))


def get_meals_range(start, end):
    return _rows("SELECT * FROM meals WHERE date BETWEEN ? AND ? ORDER BY date, time", (start, end))


def delete_meal(meal_id):
    _exec("DELETE FROM meals WHERE id = ?", (meal_id,))


def daily_nutrition_totals(day):
    row = _row(
        """SELECT COALESCE(SUM(calorie),0) calorie, COALESCE(SUM(proteine),0) proteine,
                  COALESCE(SUM(grassi),0) grassi, COALESCE(SUM(carboidrati),0) carboidrati,
                  COALESCE(SUM(zinco),0) zinco, COALESCE(SUM(vitamina_d),0) vitamina_d,
                  COALESCE(SUM(magnesio),0) magnesio, COALESCE(SUM(grassi_saturi),0) grassi_saturi,
                  COALESCE(SUM(omega3),0) omega3
           FROM meals WHERE date = ?""",
        (day,),
    )
    return row


def nutrition_totals_by_day(start, end):
    return _rows(
        """SELECT date, SUM(calorie) calorie, SUM(proteine) proteine,
                  SUM(zinco) zinco, SUM(vitamina_d) vitamina_d, SUM(magnesio) magnesio
           FROM meals WHERE date BETWEEN ? AND ? GROUP BY date ORDER BY date""",
        (start, end),
    )


def add_food_experience(day, descrizione, luogo, voto):
    return _exec(
        "INSERT INTO food_experiences (date, descrizione, luogo, voto) VALUES (?, ?, ?, ?)",
        (day, descrizione, luogo, voto),
    )


def get_food_experiences():
    return _rows("SELECT * FROM food_experiences ORDER BY date DESC, id DESC")


def delete_food_experience(exp_id):
    _exec("DELETE FROM food_experiences WHERE id = ?", (exp_id,))


# ------------------------------------------------------------------- ROUTINE

def get_activities(include_inactive=False):
    if include_inactive:
        return _rows("SELECT * FROM routine_activities ORDER BY is_custom, id")
    return _rows("SELECT * FROM routine_activities WHERE attiva = 1 ORDER BY is_custom, id")


def add_activity(nome, categoria):
    return _exec(
        "INSERT INTO routine_activities (nome, categoria, is_custom) VALUES (?, ?, 1)",
        (nome, categoria),
    )


def deactivate_activity(activity_id):
    _exec("UPDATE routine_activities SET attiva = 0 WHERE id = ?", (activity_id,))


def get_routine_log(day):
    return _rows(
        """SELECT rl.*, ra.nome, ra.categoria FROM routine_log rl
           JOIN routine_activities ra ON ra.id = rl.activity_id
           WHERE rl.date = ?""",
        (day,),
    )


def upsert_routine_entry(day, activity_id, ora_inizio, ora_fine, completato, note):
    _exec(
        """INSERT INTO routine_log (date, activity_id, ora_inizio, ora_fine, completato, note)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(date, activity_id) DO UPDATE SET
           ora_inizio=excluded.ora_inizio, ora_fine=excluded.ora_fine,
           completato=excluded.completato, note=excluded.note""",
        (day, activity_id, ora_inizio, ora_fine, completato, note),
    )


def routine_hours_by_category(start, end):
    """Ore totali per categoria nel range (solo voci completate con orari validi)."""
    rows = _rows(
        """SELECT ra.categoria, rl.ora_inizio, rl.ora_fine FROM routine_log rl
           JOIN routine_activities ra ON ra.id = rl.activity_id
           WHERE rl.date BETWEEN ? AND ? AND rl.completato = 1
           AND rl.ora_inizio != '' AND rl.ora_fine != ''""",
        (start, end),
    )
    totals = {}
    for r in rows:
        minutes = _minutes_between(r["ora_inizio"], r["ora_fine"])
        if minutes is not None:
            totals[r["categoria"]] = totals.get(r["categoria"], 0) + minutes / 60.0
    return totals


def routine_log_range(start, end):
    return _rows(
        """SELECT rl.*, ra.nome, ra.categoria FROM routine_log rl
           JOIN routine_activities ra ON ra.id = rl.activity_id
           WHERE rl.date BETWEEN ? AND ? ORDER BY rl.date""",
        (start, end),
    )


def _minutes_between(start_hhmm, end_hhmm):
    try:
        h1, m1 = map(int, start_hhmm.split(":"))
        h2, m2 = map(int, end_hhmm.split(":"))
    except ValueError:
        return None
    minutes = (h2 * 60 + m2) - (h1 * 60 + m1)
    if minutes < 0:
        minutes += 24 * 60  # attraversa la mezzanotte
    return minutes


# --------------------------------------------------------------------- SONNO

def upsert_sleep(day, ora_addormentamento, ora_sveglia, durata_min, qualita, note):
    _exec(
        """INSERT INTO sleep_log (date, ora_addormentamento, ora_sveglia, durata_min, qualita, note)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(date) DO UPDATE SET
           ora_addormentamento=excluded.ora_addormentamento, ora_sveglia=excluded.ora_sveglia,
           durata_min=excluded.durata_min, qualita=excluded.qualita, note=excluded.note""",
        (day, ora_addormentamento, ora_sveglia, durata_min, qualita, note),
    )


def get_sleep(day):
    return _row("SELECT * FROM sleep_log WHERE date = ?", (day,))


def get_sleep_range(start, end):
    return _rows("SELECT * FROM sleep_log WHERE date BETWEEN ? AND ? ORDER BY date", (start, end))


# --------------------------------------------------------------------- UMORE

def upsert_mood(day, momento, umore, energia, stress, nota):
    _exec(
        """INSERT INTO mood_log (date, momento, umore, energia, stress, nota)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(date, momento) DO UPDATE SET
           umore=excluded.umore, energia=excluded.energia, stress=excluded.stress, nota=excluded.nota""",
        (day, momento, umore, energia, stress, nota),
    )


def get_mood(day, momento):
    return _row("SELECT * FROM mood_log WHERE date = ? AND momento = ?", (day, momento))


def get_mood_range(start, end):
    return _rows("SELECT * FROM mood_log WHERE date BETWEEN ? AND ? ORDER BY date, momento", (start, end))


# -------------------------------------------------------------------- ORMONI

def add_hormone_lab(day, testosterone, dht, cortisolo, note):
    return _exec(
        "INSERT INTO hormone_labs (date, testosterone, dht, cortisolo, note) VALUES (?, ?, ?, ?, ?)",
        (day, testosterone, dht, cortisolo, note),
    )


def get_hormone_labs():
    return _rows("SELECT * FROM hormone_labs ORDER BY date DESC")


def delete_hormone_lab(lab_id):
    _exec("DELETE FROM hormone_labs WHERE id = ?", (lab_id,))


# ------------------------------------------------------------------- JOURNAL

def upsert_journal(day, imparato, errore_ragionamento, domanda_aperta, esplorazione):
    _exec(
        """INSERT INTO journal (date, imparato, errore_ragionamento, domanda_aperta, esplorazione)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(date) DO UPDATE SET
           imparato=excluded.imparato, errore_ragionamento=excluded.errore_ragionamento,
           domanda_aperta=excluded.domanda_aperta, esplorazione=excluded.esplorazione""",
        (day, imparato, errore_ragionamento, domanda_aperta, esplorazione),
    )


def get_journal(day):
    return _row("SELECT * FROM journal WHERE date = ?", (day,))


def search_journal(keyword=""):
    if keyword:
        like = f"%{keyword}%"
        return _rows(
            """SELECT * FROM journal WHERE imparato LIKE ? OR errore_ragionamento LIKE ?
               OR domanda_aperta LIKE ? OR esplorazione LIKE ? ORDER BY date DESC""",
            (like, like, like, like),
        )
    return _rows("SELECT * FROM journal ORDER BY date DESC")


def get_journal_range(start, end):
    return _rows("SELECT * FROM journal WHERE date BETWEEN ? AND ? ORDER BY date", (start, end))


# ------------------------------------------------------------------- FINANZE

def add_expense(day, importo, categoria, nota):
    return _exec(
        "INSERT INTO expenses (date, importo, categoria, nota) VALUES (?, ?, ?, ?)",
        (day, importo, categoria, nota),
    )


def get_expenses_range(start, end):
    return _rows("SELECT * FROM expenses WHERE date BETWEEN ? AND ? ORDER BY date DESC, id DESC", (start, end))


def delete_expense(expense_id):
    _exec("DELETE FROM expenses WHERE id = ?", (expense_id,))


def expenses_by_category(start, end):
    return _rows(
        "SELECT categoria, SUM(importo) totale FROM expenses WHERE date BETWEEN ? AND ? GROUP BY categoria",
        (start, end),
    )


def save_financial_advice(testo):
    return _exec("INSERT INTO financial_advice (created_at, testo) VALUES (?, ?)", (now_iso(), testo))


def get_financial_advice_history():
    return _rows("SELECT * FROM financial_advice ORDER BY id DESC")


# ------------------------------------------------------------------ AI COACH

def upsert_daily_goals(day, goal1, goal2, goal3):
    _exec(
        """INSERT INTO daily_goals (date, goal1, goal2, goal3) VALUES (?, ?, ?, ?)
           ON CONFLICT(date) DO UPDATE SET goal1=excluded.goal1, goal2=excluded.goal2, goal3=excluded.goal3""",
        (day, goal1, goal2, goal3),
    )


def get_daily_goals(day):
    return _row("SELECT * FROM daily_goals WHERE date = ?", (day,))


def save_coach_advice(testo):
    return _exec("INSERT INTO coach_advice (created_at, testo) VALUES (?, ?)", (now_iso(), testo))


def get_coach_advice_history():
    return _rows("SELECT * FROM coach_advice ORDER BY id DESC")


# ---------------------------------------------------------------------- NEWS

def create_news_session():
    return _exec("INSERT INTO news_sessions (created_at) VALUES (?)", (now_iso(),))


def add_news_item(session_id, titolo, fonte, data_notizia, riassunto, perche_importante):
    return _exec(
        """INSERT INTO news_items (session_id, titolo, fonte, data_notizia, riassunto, perche_importante)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (session_id, titolo, fonte, data_notizia, riassunto, perche_importante),
    )


def get_news_sessions():
    return _rows("SELECT * FROM news_sessions ORDER BY id DESC")


def get_news_items(session_id):
    return _rows("SELECT * FROM news_items WHERE session_id = ? ORDER BY id", (session_id,))


def get_favorite_news():
    return _rows("SELECT * FROM news_items WHERE preferito = 1 ORDER BY id DESC")


def set_news_favorite(item_id, fav):
    _exec("UPDATE news_items SET preferito = ? WHERE id = ?", (1 if fav else 0, item_id))
