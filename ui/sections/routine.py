"""Sezione Routine: checklist giornaliera, ore per categoria, timer meditazione."""
import tkinter as tk

import customtkinter as ctk

from database import repositories as repo
from logic.routine import MeditationTimer
from ui import theme
from ui.widgets import Card, ghost_button, primary_button, section_title


class RoutineSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.timer = MeditationTimer()
        self._timer_job = None
        self._rows = {}  # activity_id -> widgets

        section_title(self, "Routine")
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        top = ctk.CTkFrame(scroll, fg_color="transparent")
        top.pack(fill="x", pady=(0, theme.PAD))
        top.grid_columnconfigure(0, weight=3)
        top.grid_columnconfigure(1, weight=2)

        # Checklist
        self.check_card = Card(top, title=f"Checklist di oggi — {repo.today()}")
        self.check_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.PAD))
        self.check_list = ctk.CTkFrame(self.check_card, fg_color="transparent")
        self.check_list.pack(fill="x", padx=theme.PAD, pady=(0, 8))
        save_row = ctk.CTkFrame(self.check_card, fg_color="transparent")
        save_row.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        primary_button(save_row, "Salva giornata", self._save_day).pack(side="left")

        # Timer meditazione
        right = ctk.CTkFrame(top, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        timer_card = Card(right, title="Timer meditazione — 10 min")
        timer_card.pack(fill="x")
        self.timer_label = ctk.CTkLabel(timer_card, text=self.timer.display,
                                        font=(theme.FONT_FAMILY, 44, "bold"), text_color=theme.TEXT)
        self.timer_label.pack(pady=(4, 8))
        timer_btns = ctk.CTkFrame(timer_card, fg_color="transparent")
        timer_btns.pack(pady=(0, theme.PAD))
        self.timer_btn = primary_button(timer_btns, "Avvia", self._toggle_timer, width=100)
        self.timer_btn.pack(side="left", padx=4)
        ghost_button(timer_btns, "Reset", self._reset_timer, width=80).pack(side="left", padx=4)

        # Nuova attività custom
        add_card = Card(right, title="Nuova attività")
        add_card.pack(fill="x", pady=(theme.PAD, 0))
        add_inner = ctk.CTkFrame(add_card, fg_color="transparent")
        add_inner.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        self.new_name = ctk.CTkEntry(add_inner, placeholder_text="Nome attività", font=theme.FONT_BODY)
        self.new_name.pack(fill="x", pady=(0, 6))
        self.new_cat = ctk.CTkEntry(add_inner, placeholder_text="Categoria (es. studio)", font=theme.FONT_BODY)
        self.new_cat.pack(fill="x", pady=(0, 8))
        primary_button(add_inner, "Aggiungi", self._add_activity).pack(anchor="w")

        # Ore per categoria
        self.hours_card = Card(scroll, title="Ore per categoria — ultimi 7 giorni")
        self.hours_card.pack(fill="x", pady=(0, theme.PAD))
        self.hours_frame = ctk.CTkFrame(self.hours_card, fg_color="transparent")
        self.hours_frame.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.refresh()

    # ----------------------------------------------------------- CHECKLIST

    def refresh(self):
        for child in self.check_list.winfo_children():
            child.destroy()
        self._rows = {}

        log = {entry["activity_id"]: entry for entry in repo.get_routine_log(repo.today())}

        header = ctk.CTkFrame(self.check_list, fg_color="transparent")
        header.pack(fill="x", pady=(0, 4))
        for text, width in (("", 30), ("Attività", 170), ("Inizio", 70), ("Fine", 70), ("Note", 0)):
            ctk.CTkLabel(header, text=text, font=theme.FONT_SMALL, text_color=theme.TEXT_FAINT,
                         width=width, anchor="w").pack(side="left", padx=4,
                                                       fill="x" if not width else None,
                                                       expand=not width)

        for act in repo.get_activities():
            entry = log.get(act["id"], {})
            row = ctk.CTkFrame(self.check_list, fg_color=theme.BG_HOVER, corner_radius=8)
            row.pack(fill="x", pady=3)

            done_var = tk.BooleanVar(value=bool(entry.get("completato", 0)))
            ctk.CTkCheckBox(row, text="", variable=done_var, width=30, checkbox_width=20,
                            checkbox_height=20, fg_color=theme.GREEN,
                            hover_color=theme.GREEN).pack(side="left", padx=(8, 0), pady=8)
            ctk.CTkLabel(row, text=act["nome"], font=theme.FONT_BODY, text_color=theme.TEXT,
                         width=170, anchor="w").pack(side="left", padx=4)
            start = ctk.CTkEntry(row, width=70, font=theme.FONT_BODY, placeholder_text="hh:mm")
            start.insert(0, entry.get("ora_inizio", ""))
            start.pack(side="left", padx=4)
            end = ctk.CTkEntry(row, width=70, font=theme.FONT_BODY, placeholder_text="hh:mm")
            end.insert(0, entry.get("ora_fine", ""))
            end.pack(side="left", padx=4)
            note = ctk.CTkEntry(row, font=theme.FONT_BODY, placeholder_text="note")
            note.insert(0, entry.get("note", ""))
            note.pack(side="left", padx=4, fill="x", expand=True)
            if act["is_custom"]:
                ghost_button(row, "✕", lambda i=act["id"]: self._remove_activity(i),
                             width=28, height=24).pack(side="right", padx=6)
            self._rows[act["id"]] = {"done": done_var, "start": start, "end": end, "note": note}

        self._refresh_hours()

    def _save_day(self):
        for activity_id, widgets in self._rows.items():
            start = widgets["start"].get().strip()
            end = widgets["end"].get().strip()
            for value, name in ((start, "inizio"), (end, "fine")):
                if value and not self._valid_time(value):
                    self.app.toast(f"Orario {name} non valido: '{value}' (usa hh:mm).", "error")
                    return
        for activity_id, widgets in self._rows.items():
            repo.upsert_routine_entry(
                repo.today(), activity_id,
                widgets["start"].get().strip(), widgets["end"].get().strip(),
                1 if widgets["done"].get() else 0, widgets["note"].get().strip(),
            )
        self.app.toast("Routine salvata.", "success")
        self._refresh_hours()

    @staticmethod
    def _valid_time(value):
        parts = value.split(":")
        if len(parts) != 2:
            return False
        try:
            h, m = int(parts[0]), int(parts[1])
        except ValueError:
            return False
        return 0 <= h <= 23 and 0 <= m <= 59

    def _add_activity(self):
        nome = self.new_name.get().strip()
        cat = self.new_cat.get().strip().lower() or "altro"
        if not nome:
            self.app.toast("Inserisci il nome dell'attività.", "error")
            return
        try:
            repo.add_activity(nome, cat)
        except Exception:  # noqa: BLE001 — vincolo UNIQUE sul nome
            self.app.toast(f"Esiste già un'attività chiamata '{nome}'.", "error")
            return
        self.new_name.delete(0, "end")
        self.new_cat.delete(0, "end")
        self.refresh()

    def _remove_activity(self, activity_id):
        repo.deactivate_activity(activity_id)
        self.refresh()

    # --------------------------------------------------------------- TIMER

    def _toggle_timer(self):
        if self.timer.running:
            self.timer.pause()
            self.timer_btn.configure(text="Riprendi")
            return
        self.timer.start()
        self.timer_btn.configure(text="Pausa")
        if not self._timer_job:
            self._tick()

    def _reset_timer(self):
        self.timer.reset()
        self.timer_btn.configure(text="Avvia")
        self.timer_label.configure(text=self.timer.display, text_color=theme.TEXT)

    def _tick(self):
        self._timer_job = None
        finished = self.timer.tick()
        self.timer_label.configure(text=self.timer.display)
        if finished:
            self.timer_label.configure(text_color=theme.GREEN)
            self.timer_btn.configure(text="Avvia")
            self.app.toast("Meditazione completata. 10 minuti pieni.", "success")
            return
        if self.timer.running:
            self._timer_job = self.after(1000, self._tick)

    # ------------------------------------------------------ ORE PER CATEGORIA

    def _refresh_hours(self):
        for child in self.hours_frame.winfo_children():
            child.destroy()
        totals = repo.routine_hours_by_category(repo.days_ago(6), repo.today())
        if not totals:
            ctk.CTkLabel(self.hours_frame, text="Completa attività con orari per vedere le ore.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
            return
        max_hours = max(totals.values())
        for i, (cat, hours) in enumerate(sorted(totals.items(), key=lambda kv: -kv[1])):
            row = ctk.CTkFrame(self.hours_frame, fg_color="transparent")
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=cat.capitalize(), font=theme.FONT_BODY, text_color=theme.TEXT_DIM,
                         width=140, anchor="w").pack(side="left")
            bar = ctk.CTkProgressBar(row, height=12, corner_radius=6, fg_color=theme.BG_HOVER,
                                     progress_color=theme.CHART_COLORS[i % len(theme.CHART_COLORS)])
            bar.set(hours / max_hours if max_hours else 0)
            bar.pack(side="left", fill="x", expand=True, padx=8)
            ctk.CTkLabel(row, text=f"{hours:.1f} h", font=theme.FONT_BODY, text_color=theme.TEXT,
                         width=60, anchor="e").pack(side="left")
