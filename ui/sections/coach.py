"""AI Coach: obiettivi del giorno + consiglio Gemini basato sugli ultimi 7 giorni."""
import customtkinter as ctk

from api import gemini_client
from api.gemini_client import GeminiError
from database import repositories as repo
from logic.context_builder import build_context
from ui import theme
from ui.widgets import Card, ghost_button, primary_button, run_async, section_title


class CoachSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._current_advice = None
        section_title(self, "AI Coach",
                      "Ogni mattina: 3 obiettivi. Il coach legge gli ultimi 7 giorni "
                      "(le Esperienze Gastronomiche restano private).")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        goals_card = Card(scroll, title=f"Obiettivi di oggi — {repo.today()}")
        goals_card.pack(fill="x", pady=(0, theme.PAD))
        goals_inner = ctk.CTkFrame(goals_card, fg_color="transparent")
        goals_inner.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        self.goal_entries = []
        for i in range(3):
            entry = ctk.CTkEntry(goals_inner, placeholder_text=f"Obiettivo {i + 1}",
                                 font=theme.FONT_BODY)
            entry.pack(fill="x", pady=4)
            self.goal_entries.append(entry)
        btn_row = ctk.CTkFrame(goals_inner, fg_color="transparent")
        btn_row.pack(fill="x", pady=(8, 0))
        self.coach_btn = primary_button(btn_row, "Chiedi al coach", self._ask_coach)
        self.coach_btn.pack(side="left")
        self.status = ctk.CTkLabel(btn_row, text="", font=theme.FONT_SMALL,
                                   text_color=theme.TEXT_DIM)
        self.status.pack(side="left", padx=10)

        advice_card = Card(scroll, title="Il coach dice")
        advice_card.pack(fill="x", pady=(0, theme.PAD))
        self.advice_inner = ctk.CTkFrame(advice_card, fg_color="transparent")
        self.advice_inner.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        self.advice_box = ctk.CTkTextbox(self.advice_inner, height=260, font=theme.FONT_BODY,
                                         fg_color=theme.BG_HOVER, wrap="word")
        self.placeholder = ctk.CTkLabel(self.advice_inner,
                                        text="Inserisci i 3 obiettivi e chiedi al coach.",
                                        font=theme.FONT_BODY, text_color=theme.TEXT_FAINT)
        self.placeholder.pack(anchor="w")
        self.save_btn = ghost_button(self.advice_inner, "Salva consiglio", self._save_advice, width=130)

        history_card = Card(scroll, title="Consigli salvati")
        history_card.pack(fill="x", pady=(0, theme.PAD))
        self.history_frame = ctk.CTkFrame(history_card, fg_color="transparent")
        self.history_frame.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.refresh()

    def refresh(self):
        goals = repo.get_daily_goals(repo.today())
        if goals:
            for i, key in enumerate(("goal1", "goal2", "goal3")):
                self.goal_entries[i].delete(0, "end")
                self.goal_entries[i].insert(0, goals[key])
        self._refresh_history()

    def _ask_coach(self):
        goals = [e.get().strip() for e in self.goal_entries]
        if not all(goals):
            self.app.toast("Inserisci tutti e 3 gli obiettivi del giorno.", "error")
            return
        repo.upsert_daily_goals(repo.today(), *goals)
        self.coach_btn.configure(state="disabled")
        self.status.configure(text="Il coach sta leggendo i tuoi ultimi 7 giorni…")
        config = self.app.config_data
        run_async(self,
                  lambda: gemini_client.coach_advice(build_context(config), goals, config),
                  self._on_advice, self._on_error)

    def _on_advice(self, text):
        self._current_advice = text
        self.coach_btn.configure(state="normal")
        self.status.configure(text="")
        self.placeholder.pack_forget()
        self.advice_box.pack(fill="x", pady=(0, 8))
        self.advice_box.delete("1.0", "end")
        self.advice_box.insert("1.0", text)
        self.save_btn.pack(anchor="w")

    def _on_error(self, e):
        self.coach_btn.configure(state="normal")
        self.status.configure(text="")
        msg = str(e) if isinstance(e, GeminiError) else f"Errore inatteso: {e}"
        self.app.toast(msg, "error")

    def _save_advice(self):
        if self._current_advice:
            repo.save_coach_advice(self._current_advice)
            self.app.toast("Consiglio salvato.", "success")
            self._refresh_history()

    def _refresh_history(self):
        for child in self.history_frame.winfo_children():
            child.destroy()
        history = repo.get_coach_advice_history()
        if not history:
            ctk.CTkLabel(self.history_frame, text="Nessun consiglio salvato.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
            return
        for item in history[:10]:
            card = ctk.CTkFrame(self.history_frame, fg_color=theme.BG_HOVER, corner_radius=8)
            card.pack(fill="x", pady=3)
            ctk.CTkLabel(card, text=item["created_at"], font=theme.FONT_SMALL,
                         text_color=theme.ACCENT).pack(anchor="w", padx=12, pady=(8, 0))
            ctk.CTkLabel(card, text=item["testo"], font=theme.FONT_BODY, text_color=theme.TEXT,
                         wraplength=860, justify="left").pack(anchor="w", padx=12, pady=(2, 8))
