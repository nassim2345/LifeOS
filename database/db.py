"""Connessione SQLite e inizializzazione schema."""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "lifeos.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    time TEXT NOT NULL,
    nome TEXT NOT NULL,
    quantita TEXT NOT NULL,
    calorie REAL DEFAULT 0,
    proteine REAL DEFAULT 0,
    grassi REAL DEFAULT 0,
    carboidrati REAL DEFAULT 0,
    zinco REAL DEFAULT 0,
    vitamina_d REAL DEFAULT 0,
    magnesio REAL DEFAULT 0,
    grassi_saturi REAL DEFAULT 0,
    omega3 REAL DEFAULT 0,
    contesto TEXT DEFAULT 'casa',
    qualita INTEGER DEFAULT 5
);

CREATE TABLE IF NOT EXISTS food_experiences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    descrizione TEXT NOT NULL,
    luogo TEXT DEFAULT '',
    voto INTEGER DEFAULT 5
);

CREATE TABLE IF NOT EXISTS routine_activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL,
    is_custom INTEGER DEFAULT 0,
    attiva INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS routine_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    activity_id INTEGER NOT NULL REFERENCES routine_activities(id),
    ora_inizio TEXT DEFAULT '',
    ora_fine TEXT DEFAULT '',
    completato INTEGER DEFAULT 0,
    note TEXT DEFAULT '',
    UNIQUE(date, activity_id)
);

CREATE TABLE IF NOT EXISTS sleep_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL UNIQUE,
    ora_addormentamento TEXT NOT NULL,
    ora_sveglia TEXT NOT NULL,
    durata_min INTEGER NOT NULL,
    qualita INTEGER DEFAULT 5,
    note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS mood_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    momento TEXT NOT NULL CHECK(momento IN ('mattina','sera')),
    umore INTEGER DEFAULT 5,
    energia INTEGER DEFAULT 5,
    stress INTEGER DEFAULT 5,
    nota TEXT DEFAULT '',
    UNIQUE(date, momento)
);

CREATE TABLE IF NOT EXISTS hormone_labs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    testosterone REAL,
    dht REAL,
    cortisolo REAL,
    note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL UNIQUE,
    imparato TEXT DEFAULT '',
    errore_ragionamento TEXT DEFAULT '',
    domanda_aperta TEXT DEFAULT '',
    esplorazione TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    importo REAL NOT NULL,
    categoria TEXT NOT NULL,
    nota TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS financial_advice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    testo TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL UNIQUE,
    goal1 TEXT DEFAULT '',
    goal2 TEXT DEFAULT '',
    goal3 TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS coach_advice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    testo TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS news_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS news_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES news_sessions(id),
    titolo TEXT NOT NULL,
    fonte TEXT DEFAULT '',
    data_notizia TEXT DEFAULT '',
    riassunto TEXT DEFAULT '',
    perche_importante TEXT DEFAULT '',
    preferito INTEGER DEFAULT 0
);
"""

_DEFAULT_ACTIVITIES = [
    ("Studio", "studio"),
    ("Lettura", "lettura"),
    ("Esercizio fisico", "esercizio"),
    ("Meditazione", "meditazione"),
    ("Videogiochi", "videogiochi"),
]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Crea le tabelle se non esistono e inserisce le attività predefinite."""
    conn = get_connection()
    try:
        conn.executescript(_SCHEMA)
        for nome, categoria in _DEFAULT_ACTIVITIES:
            conn.execute(
                "INSERT OR IGNORE INTO routine_activities (nome, categoria, is_custom) VALUES (?, ?, 0)",
                (nome, categoria),
            )
        conn.commit()
    finally:
        conn.close()
