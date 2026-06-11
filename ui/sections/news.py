"""AGI & AI News: notizie via Gemini con web search, preferiti, storico sessioni."""
import customtkinter as ctk

from api import gemini_client
from api.gemini_client import GeminiError
from database import repositories as repo
from ui import theme
from ui.widgets import Card, ghost_button, primary_button, run_async, section_title


class NewsSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._current_session = None
        section_title(self, "AGI & AI News")

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=theme.PAD_LG, pady=(0, theme.PAD))
        self.fetch_btn = primary_button(bar, "Aggiorna notizie", self._fetch)
        self.fetch_btn.pack(side="left")
        self.status = ctk.CTkLabel(bar, text="", font=theme.FONT_SMALL, text_color=theme.TEXT_DIM)
        self.status.pack(side="left", padx=10)
        ctk.CTkLabel(bar, text="Sessione:", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(side="left", padx=(20, 6))
        self.session_menu = ctk.CTkOptionMenu(bar, values=["—"], command=self._on_session_pick,
                                              fg_color=theme.BG_HOVER, button_color=theme.BG_HOVER,
                                              font=theme.FONT_SMALL, width=180)
        self.session_menu.pack(side="left")
        ghost_button(bar, "★ Preferiti", self._show_favorites, width=100).pack(side="left", padx=8)

        self.cards_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.cards_frame.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        self.refresh()

    def refresh(self):
        self._reload_sessions()
        sessions = repo.get_news_sessions()
        if sessions:
            self._current_session = sessions[0]["id"]
            self._show_items(repo.get_news_items(self._current_session))
        else:
            self._empty("Nessuna sessione: premi \"Aggiorna notizie\" per cercare le ultime novità AI.")

    def _reload_sessions(self):
        sessions = repo.get_news_sessions()
        if sessions:
            values = [f"#{s['id']} — {s['created_at']}" for s in sessions]
            self.session_menu.configure(values=values)
            self.session_menu.set(values[0])
        else:
            self.session_menu.configure(values=["—"])
            self.session_menu.set("—")

    def _on_session_pick(self, value):
        if value == "—":
            return
        session_id = int(value.split("—")[0].strip().lstrip("#"))
        self._current_session = session_id
        self._show_items(repo.get_news_items(session_id))

    def _fetch(self):
        self.fetch_btn.configure(state="disabled")
        self.status.configure(text="Cerco le notizie degli ultimi 7 giorni…")
        run_async(self, gemini_client.fetch_ai_news, self._on_news, self._on_error)

    def _on_news(self, items):
        self.fetch_btn.configure(state="normal")
        self.status.configure(text="")
        session_id = repo.create_news_session()
        for item in items:
            repo.add_news_item(session_id, item["titolo"], item["fonte"], item["data"],
                               item["riassunto"], item["perche_importante"])
        self._current_session = session_id
        self._reload_sessions()
        self._show_items(repo.get_news_items(session_id))

    def _on_error(self, e):
        self.fetch_btn.configure(state="normal")
        self.status.configure(text="")
        msg = str(e) if isinstance(e, GeminiError) else f"Errore inatteso: {e}"
        self.app.toast(msg, "error")

    def _empty(self, message):
        for child in self.cards_frame.winfo_children():
            child.destroy()
        ctk.CTkLabel(self.cards_frame, text=message, font=theme.FONT_BODY,
                     text_color=theme.TEXT_FAINT).pack(pady=40)

    def _show_favorites(self):
        items = repo.get_favorite_news()
        if not items:
            self._empty("Nessuna notizia tra i preferiti.")
            return
        self._show_items(items)

    def _show_items(self, items):
        for child in self.cards_frame.winfo_children():
            child.destroy()
        if not items:
            self._empty("Sessione vuota.")
            return
        for item in items:
            card = ctk.CTkFrame(self.cards_frame, fg_color=theme.BG_CARD,
                                corner_radius=theme.RADIUS)
            card.pack(fill="x", pady=5)
            head = ctk.CTkFrame(card, fg_color="transparent")
            head.pack(fill="x", padx=theme.PAD, pady=(theme.PAD, 0))
            ctk.CTkLabel(head, text=item["titolo"], font=theme.FONT_SUBTITLE,
                         text_color=theme.TEXT, wraplength=760,
                         justify="left").pack(side="left", anchor="w")
            fav_text = "★" if item["preferito"] else "☆"
            fav_color = theme.YELLOW if item["preferito"] else theme.TEXT_FAINT
            fav_btn = ctk.CTkButton(head, text=fav_text, width=34, height=28,
                                    fg_color="transparent", hover_color=theme.BG_HOVER,
                                    text_color=fav_color, font=(theme.FONT_FAMILY, 18),
                                    command=lambda i=item: self._toggle_fav(i))
            fav_btn.pack(side="right")
            meta = " · ".join(p for p in (item["fonte"], item["data_notizia"]) if p)
            if meta:
                ctk.CTkLabel(card, text=meta, font=theme.FONT_SMALL,
                             text_color=theme.TEXT_FAINT).pack(anchor="w", padx=theme.PAD)
            ctk.CTkLabel(card, text=item["riassunto"], font=theme.FONT_BODY,
                         text_color=theme.TEXT_DIM, wraplength=860,
                         justify="left").pack(anchor="w", padx=theme.PAD, pady=(6, 0))
            if item["perche_importante"]:
                ctk.CTkLabel(card, text=f"Perché conta: {item['perche_importante']}",
                             font=theme.FONT_BODY, text_color=theme.ACCENT, wraplength=860,
                             justify="left").pack(anchor="w", padx=theme.PAD, pady=(6, 0))
            ctk.CTkFrame(card, fg_color="transparent", height=theme.PAD).pack()

    def _toggle_fav(self, item):
        repo.set_news_favorite(item["id"], not item["preferito"])
        if self._current_session:
            self._show_items(repo.get_news_items(self._current_session))
