"""Journal cognitivo: tre domande serali + esplorazione, storico con ricerca."""
import customtkinter as ctk

from database import repositories as repo
from ui import theme
from ui.widgets import Card, ghost_button, primary_button, section_title

FIELDS = [
    ("imparato", "Cosa ho imparato oggi"),
    ("errore_ragionamento", "Dove ho ragionato male o mi sono fatto fregare"),
    ("domanda_aperta", "Domanda aperta da risolvere"),
]


class JournalSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        section_title(self, "Journal cognitivo",
                      "Questo journal viene letto dall'AI Coach per collegare mente e dati fisici.")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        form_card = Card(scroll, title=f"Sera — {repo.today()}")
        form_card.pack(fill="x", pady=(0, theme.PAD))
        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.boxes = {}
        for key, label in FIELDS:
            ctk.CTkLabel(form, text=label, font=theme.FONT_BODY,
                         text_color=theme.TEXT_DIM).pack(anchor="w", pady=(6, 2))
            box = ctk.CTkTextbox(form, height=64, font=theme.FONT_BODY,
                                 fg_color=theme.BG_HOVER, wrap="word")
            box.pack(fill="x")
            self.boxes[key] = box

        ctk.CTkLabel(form, text="Libro o argomento in esplorazione (opzionale)",
                     font=theme.FONT_BODY, text_color=theme.TEXT_DIM).pack(anchor="w", pady=(10, 2))
        self.explore_entry = ctk.CTkEntry(form, font=theme.FONT_BODY)
        self.explore_entry.pack(fill="x", pady=(0, 10))
        primary_button(form, "Salva journal", self._save).pack(anchor="w")

        history_card = Card(scroll, title="Storico")
        history_card.pack(fill="x", pady=(0, theme.PAD))
        search_row = ctk.CTkFrame(history_card, fg_color="transparent")
        search_row.pack(fill="x", padx=theme.PAD, pady=(0, 8))
        self.search_entry = ctk.CTkEntry(search_row, placeholder_text="Cerca per keyword…",
                                         font=theme.FONT_BODY, width=300)
        self.search_entry.pack(side="left", padx=(0, 8))
        self.search_entry.bind("<Return>", lambda _e: self._refresh_history())
        ghost_button(search_row, "Cerca", self._refresh_history, width=80).pack(side="left")
        self.history_frame = ctk.CTkFrame(history_card, fg_color="transparent")
        self.history_frame.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.refresh()

    def _save(self):
        values = {key: self.boxes[key].get("1.0", "end").strip() for key, _ in FIELDS}
        if not any(values.values()):
            self.app.toast("Scrivi almeno una risposta prima di salvare.", "error")
            return
        repo.upsert_journal(repo.today(), values["imparato"], values["errore_ragionamento"],
                            values["domanda_aperta"], self.explore_entry.get().strip())
        self.app.toast("Journal salvato.", "success")
        self._refresh_history()

    def refresh(self):
        existing = repo.get_journal(repo.today())
        if existing:
            for key, _ in FIELDS:
                self.boxes[key].delete("1.0", "end")
                self.boxes[key].insert("1.0", existing[key])
            self.explore_entry.delete(0, "end")
            self.explore_entry.insert(0, existing["esplorazione"])
        self._refresh_history()

    def _refresh_history(self):
        for child in self.history_frame.winfo_children():
            child.destroy()
        keyword = self.search_entry.get().strip()
        entries = repo.search_journal(keyword)
        if not entries:
            msg = f"Nessun risultato per '{keyword}'." if keyword else "Nessuna voce ancora."
            ctk.CTkLabel(self.history_frame, text=msg, font=theme.FONT_BODY,
                         text_color=theme.TEXT_FAINT).pack(anchor="w")
            return
        labels = dict(FIELDS)
        for entry in entries[:30]:
            card = ctk.CTkFrame(self.history_frame, fg_color=theme.BG_HOVER, corner_radius=8)
            card.pack(fill="x", pady=4)
            head = ctk.CTkFrame(card, fg_color="transparent")
            head.pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(head, text=entry["date"], font=theme.FONT_SMALL,
                         text_color=theme.ACCENT).pack(side="left")
            if entry["esplorazione"]:
                ctk.CTkLabel(head, text=f"◈ {entry['esplorazione']}", font=theme.FONT_SMALL,
                             text_color=theme.PURPLE).pack(side="left", padx=12)
            for key in ("imparato", "errore_ragionamento", "domanda_aperta"):
                if entry[key]:
                    ctk.CTkLabel(card, text=labels[key], font=theme.FONT_SMALL,
                                 text_color=theme.TEXT_FAINT).pack(anchor="w", padx=12, pady=(6, 0))
                    ctk.CTkLabel(card, text=entry[key], font=theme.FONT_BODY, text_color=theme.TEXT,
                                 wraplength=860, justify="left").pack(anchor="w", padx=12)
            ctk.CTkFrame(card, fg_color="transparent", height=8).pack()
