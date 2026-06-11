"""Gestione di config.json: creazione al primo avvio, lettura, scrittura, validazione."""
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

DEFAULT_CONFIG = {
    "api_key": "INSERISCI_QUI_LA_TUA_GEMINI_API_KEY",
    "nome_utente": "",
    "eta": 0,
    "occupazione": "",
    "budget_mensile": 0,
    "obiettivo_calorico": 2500,
    "obiettivo_proteine": 120,
    "peso_kg": 0,
    "altezza_cm": 0,
}

API_KEY_PLACEHOLDER = "INSERISCI_QUI_LA_TUA_GEMINI_API_KEY"


def ensure_config():
    """Crea config.json con i default se non esiste.

    Ritorna (config, created): created=True se il file è stato appena creato.
    """
    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2, ensure_ascii=False)
        return dict(DEFAULT_CONFIG), True
    return load_config(), False


def load_config():
    """Carica config.json; reintegra eventuali chiavi mancanti con i default."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
    except (json.JSONDecodeError, OSError):
        # File corrotto o illeggibile: non sovrascrivere, lavora con i default in memoria
        return dict(DEFAULT_CONFIG)
    changed = False
    for key, value in DEFAULT_CONFIG.items():
        if key not in config:
            config[key] = value
            changed = True
    if changed:
        save_config(config)
    return config


def save_config(config):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def api_key_configured(config):
    """True se la chiave API è stata impostata dall'utente."""
    key = (config.get("api_key") or "").strip()
    return key != "" and key != API_KEY_PLACEHOLDER
