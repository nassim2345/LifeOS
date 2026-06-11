# LifeOS

App desktop per Windows che tiene insieme nutrizione, routine, sonno, umore, stime ormonali, journal cognitivo, finanze, AI coach e notizie sul mondo AI. Tutti i dati restano sul tuo computer in un database locale; le funzioni AI usano Gemini di Google.

---

## Installazione passo passo (nessuna esperienza richiesta)

### 1. Installa Python

1. Vai su <https://www.python.org/downloads/> e clicca il pulsante giallo **Download Python 3.x**.
2. Apri il file scaricato.
3. **IMPORTANTE:** nella prima schermata spunta la casella **"Add python.exe to PATH"** in basso, poi clicca **Install Now**.
4. Attendi la fine e chiudi la finestra.

### 2. Apri il terminale nella cartella di LifeOS

1. Apri **Esplora file** e vai nella cartella `LifeOS` (quella che contiene questo file README e `main.py`).
2. Clicca sulla **barra dell'indirizzo** in alto (dove c'è scritto il percorso), scrivi `cmd` e premi **Invio**.
3. Si apre una finestra nera: è il terminale, già posizionato nella cartella giusta.

### 3. Installa le dipendenze

Nel terminale scrivi questo comando e premi **Invio**:

```
pip install -r requirements.txt
```

Attendi che finisca (può richiedere qualche minuto la prima volta).

### 4. Avvia LifeOS

Sempre nel terminale:

```
python main.py
```

Si apre la finestra di LifeOS. Le prossime volte ti basterà ripetere solo il passo 2 e questo comando.

### 5. Inserisci la chiave API di Gemini (per le funzioni AI)

Al primo avvio LifeOS crea automaticamente il file `config.json` nella cartella dell'app e te lo segnala con un messaggio. Le funzioni AI (valori nutrizionali automatici, AI Coach, consigli finanziari, notizie) richiedono una chiave gratuita:

1. Vai su <https://aistudio.google.com/apikey> e accedi con un account Google.
2. Clicca **Create API key** e copia la chiave.
3. In LifeOS apri **Impostazioni** (in fondo alla barra laterale), incolla la chiave nel campo **Chiave API Gemini** e clicca **Salva impostazioni**.

In alternativa puoi aprire `config.json` con il Blocco note e incollare la chiave al posto di `INSERISCI_QUI_LA_TUA_GEMINI_API_KEY`.

> Senza chiave l'app funziona comunque: solo le funzioni AI restano disattivate e te lo segnalano con un messaggio chiaro.

---

## Le sezioni

| Sezione | Cosa fa |
|---|---|
| **Dashboard** | Punteggio giornaliero 0-100, confronto settimana su settimana, heatmap della routine, alert intelligenti, record personali |
| **Nutrizione** | Diario pasti con valori nutrizionali compilati dall'AI (correggibili prima del salvataggio), obiettivo calorico con alert sotto 2800 kcal, surplus/deficit settimanale. Sottosezione privata "Esperienze gastronomiche" |
| **Routine** | Checklist giornaliera con orari e note, attività personalizzate, ore per categoria, timer meditazione da 10 minuti con suono |
| **Sonno** | Ora di addormentamento e sveglia con durata calcolata, qualità, grafico 30 giorni |
| **Umore** | Check-in mattina e sera (umore, energia, stress), grafico 30 giorni |
| **Ormoni** | Stima indicativa NON clinica di testosterone, DHT e cortisolo dalle tue abitudini; inserimento valori reali da esami del sangue |
| **Journal** | Tre domande serali per allenare il pensiero, ricerca per parola chiave |
| **Finanze** | Spese per categoria, budget mensile, grafico a torta, educazione finanziaria via AI |
| **AI Coach** | Ogni mattina inserisci 3 obiettivi: il coach legge i tuoi ultimi 7 giorni (mai le esperienze gastronomiche) e ti risponde |
| **AGI & AI News** | Le 8 notizie AI più importanti degli ultimi 7 giorni, preferiti e storico |
| **Impostazioni** | Nome, chiave API, budget, obiettivi calorici e proteici, peso, altezza |

I grafici hanno il pulsante **"Apri interattivo ⤢"** che apre la versione Plotly con zoom e tooltip in una finestra separata.

## Dove sono i miei dati

- `lifeos.db` — tutti i tuoi dati, in un database SQLite nella cartella dell'app
- `config.json` — le tue impostazioni e la chiave API

Per fare un backup basta copiare questi due file. Nessun dato lascia il tuo computer, tranne ciò che viene inviato a Gemini quando usi esplicitamente una funzione AI.

## Problemi comuni

| Problema | Soluzione |
|---|---|
| `python non è riconosciuto...` | Python non è nel PATH: reinstallalo spuntando **Add python.exe to PATH** |
| `pip non è riconosciuto...` | Stessa causa: reinstalla Python come sopra |
| Le funzioni AI danno errore "Chiave API non configurata" | Inserisci la chiave in Impostazioni (passo 5) |
| Errore "Quota API esaurita" | Hai superato il limite gratuito di Gemini: aspetta qualche minuto e riprova |
| La finestra non si apre | Esegui `python main.py` dal terminale e leggi il messaggio di errore; quasi sempre manca `pip install -r requirements.txt` |
