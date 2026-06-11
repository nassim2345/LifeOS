"""Unico punto di contatto con l'API Gemini.

Tutte le funzioni sollevano GeminiError con un messaggio leggibile dall'utente.
La chiave API viene SEMPRE letta da config.json, mai hardcodata.
"""
import json
import re

from logic.config_manager import api_key_configured, load_config

MODEL_NAME = "gemini-1.5-flash"


class GeminiError(Exception):
    """Errore leggibile dall'utente. kind: no_key | invalid_key | quota | network | bad_response | unknown"""

    def __init__(self, message, kind="unknown"):
        super().__init__(message)
        self.kind = kind


def _classify_exception(e):
    text = str(e)
    low = text.lower()
    if "api key not valid" in low or "api_key_invalid" in low or "permission" in low or "401" in text or "403" in text:
        return GeminiError(
            "Chiave API non valida o senza permessi. Controlla il campo api_key in Impostazioni.",
            "invalid_key",
        )
    if "quota" in low or "429" in text or "resource has been exhausted" in low or "rate limit" in low:
        return GeminiError(
            "Quota API esaurita o limite di richieste raggiunto. Riprova tra qualche minuto.",
            "quota",
        )
    if any(k in low for k in ("deadline", "unavailable", "connection", "network", "timed out", "timeout",
                              "getaddrinfo", "dns", "ssl")):
        return GeminiError(
            "Problema di rete nel contattare Gemini. Controlla la connessione e riprova.",
            "network",
        )
    return GeminiError(f"Errore inatteso dall'API Gemini: {text[:300]}", "unknown")


def _get_model(system_instruction=None, tools=None):
    config = load_config()
    if not api_key_configured(config):
        raise GeminiError(
            "Chiave API Gemini non configurata. Inseriscila in Impostazioni (campo api_key).",
            "no_key",
        )
    try:
        import google.generativeai as genai
    except ImportError:
        raise GeminiError(
            "Libreria google-generativeai non installata. Esegui: pip install -r requirements.txt",
            "unknown",
        )
    genai.configure(api_key=config["api_key"].strip())
    kwargs = {}
    if system_instruction:
        kwargs["system_instruction"] = system_instruction
    if tools:
        kwargs["tools"] = tools
    return genai.GenerativeModel(MODEL_NAME, **kwargs)


def _generate_text(prompt, system_instruction=None, tools=None):
    model = _get_model(system_instruction=system_instruction, tools=tools)
    try:
        response = model.generate_content(prompt)
        text = response.text
    except GeminiError:
        raise
    except Exception as e:  # noqa: BLE001 — mappiamo qualsiasi errore SDK in GeminiError
        raise _classify_exception(e)
    if not text or not text.strip():
        raise GeminiError("Gemini ha restituito una risposta vuota. Riprova.", "bad_response")
    return text.strip()


def _extract_json(text):
    """Estrae il primo blocco JSON (oggetto o array) da una risposta, anche con fence markdown."""
    cleaned = re.sub(r"```(?:json)?", "", text).strip().strip("`").strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        start = cleaned.find(opener)
        end = cleaned.rfind(closer)
        if start != -1 and end > start:
            candidate = cleaned[start:end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
    raise GeminiError(
        "Gemini ha risposto in un formato non interpretabile (JSON non valido). Riprova.",
        "bad_response",
    )


# ------------------------------------------------------------------ NUTRIZIONE

NUTRITION_KEYS = ["calorie", "proteine", "grassi", "carboidrati", "zinco",
                  "vitamina_d", "magnesio", "grassi_saturi", "omega3"]


def nutrition_lookup(quantita, alimento):
    """Valori nutrizionali stimati per una quantità di alimento. Ritorna dict con NUTRITION_KEYS."""
    prompt = (
        f"Dammi i valori nutrizionali per {quantita} di {alimento}: calorie, proteine (g), "
        "grassi (g), carboidrati (g), zinco (mg), vitamina D (mcg), magnesio (mg), "
        "grassi saturi (g), omega-3 (mg). Rispondi solo con JSON valido senza testo aggiuntivo, "
        "formato: {calorie, proteine, grassi, carboidrati, zinco, vitamina_d, magnesio, "
        "grassi_saturi, omega3}."
    )
    data = _extract_json(_generate_text(prompt))
    if not isinstance(data, dict):
        raise GeminiError("Risposta nutrizionale in formato inatteso. Riprova.", "bad_response")
    result = {}
    for key in NUTRITION_KEYS:
        try:
            result[key] = float(data.get(key, 0) or 0)
        except (TypeError, ValueError):
            result[key] = 0.0
    return result


# --------------------------------------------------------------------- FINANZE

def _user_profile_line(config):
    """Riassume il profilo utente dal config; campi non impostati vengono omessi."""
    parts = []
    eta = config.get("eta") or 0
    if eta:
        parts.append(f"{eta} anni")
    altezza = config.get("altezza_cm") or 0
    peso = config.get("peso_kg") or 0
    if altezza:
        parts.append(f"{altezza:g}cm")
    if peso:
        parts.append(f"{peso:g}kg")
    occupazione = (config.get("occupazione") or "").strip()
    if occupazione:
        parts.append(occupazione)
    return ", ".join(parts) if parts else "profilo non specificato"


FINANCE_SYSTEM_PROMPT_TEMPLATE = (
    "Sei un educatore finanziario, non un consulente. Profilo utente: {profile}. "
    "Basandoti sulle sue spese degli ultimi 30 giorni e sul suo budget, dagli informazioni "
    "concrete su: dove sta sprecando, concetti base di investimento adatti al suo livello "
    "(ETF, PAC, indici), strumenti disponibili nel suo contesto. Sii diretto e pratico. "
    "Non dare consigli su titoli specifici. Max 350 parole."
)


def financial_advice(expenses_summary, budget, config):
    prompt = (
        f"Budget mensile dell'utente: {budget}€.\n"
        f"Spese degli ultimi 30 giorni:\n{expenses_summary}"
    )
    system = FINANCE_SYSTEM_PROMPT_TEMPLATE.format(profile=_user_profile_line(config))
    return _generate_text(prompt, system_instruction=system)


# -------------------------------------------------------------------- AI COACH

COACH_SYSTEM_PROMPT_TEMPLATE = (
    "Sei un coach personale con la filosofia di chi vive intensamente e consapevolmente — "
    "non un ottimizzatore sterile. Diretto, concreto, senza bullshit. Profilo utente: "
    "{profile}. Obiettivo dichiarato: capacità intellettuale reale e fisico solido. Se vedi "
    "deficit calorico cronico, è la priorità assoluta. Collega i dati fisici al journal "
    "cognitivo — se sta esplorando un argomento, connettilo agli obiettivi del giorno. "
    "Max 400 parole, punti concreti."
)


def coach_advice(context, goals, config):
    prompt = (
        f"Obiettivi di oggi dichiarati dall'utente:\n1. {goals[0]}\n2. {goals[1]}\n3. {goals[2]}\n\n"
        f"Dati degli ultimi 7 giorni:\n{context}"
    )
    system = COACH_SYSTEM_PROMPT_TEMPLATE.format(profile=_user_profile_line(config))
    return _generate_text(prompt, system_instruction=system)


# ------------------------------------------------------------------------ NEWS

NEWS_PROMPT = (
    "Cerca le notizie più recenti e importanti degli ultimi 7 giorni sul mondo "
    "dell'intelligenza artificiale: nuovi modelli rilasciati, breakthrough scientifici, sviluppi "
    "verso AGI, mosse strategiche delle grandi aziende AI, paper rilevanti. Seleziona le 8 "
    "notizie più significative. Per ognuna: titolo, fonte, data, riassunto 3-4 righe, perché è "
    "importante. Ordina per rilevanza.\n\n"
    "Rispondi SOLO con un array JSON valido senza testo aggiuntivo, formato: "
    '[{"titolo": "...", "fonte": "...", "data": "...", "riassunto": "...", '
    '"perche_importante": "..."}]'
)


def fetch_ai_news():
    """Notizie AI degli ultimi 7 giorni via Gemini con web search. Ritorna lista di dict."""
    try:
        text = _generate_text(NEWS_PROMPT, tools="google_search_retrieval")
    except GeminiError as e:
        if e.kind == "unknown":
            # Alcune versioni SDK/API rifiutano il tool: fallback senza search, dichiarato.
            text = _generate_text(NEWS_PROMPT)
        else:
            raise
    data = _extract_json(text)
    if not isinstance(data, list):
        raise GeminiError("Risposta notizie in formato inatteso. Riprova.", "bad_response")
    items = []
    for item in data[:8]:
        if isinstance(item, dict) and item.get("titolo"):
            items.append({
                "titolo": str(item.get("titolo", "")),
                "fonte": str(item.get("fonte", "")),
                "data": str(item.get("data", "")),
                "riassunto": str(item.get("riassunto", "")),
                "perche_importante": str(item.get("perche_importante", "")),
            })
    if not items:
        raise GeminiError("Nessuna notizia interpretabile nella risposta. Riprova.", "bad_response")
    return items
