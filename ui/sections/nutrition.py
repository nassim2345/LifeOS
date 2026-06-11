"""Sezione Nutrizione: diario alimentare con AI pre-fill + Esperienze gastronomiche."""
from datetime import datetime

import customtkinter as ctk

from api import gemini_client
from api.gemini_client import GeminiError
from database import repositories as repo
from logic import nutrition as nutrition_logic
from ui import theme
from ui.charts import EmbeddedChart, plotly_layout, style_axes
from ui.widgets import (Card, ProgressRow, Slider1to10, StatBox, ghost_button,
                        primary_button, run_async, section_title)

CONTESTI = ["casa", "fuori", "cucinato", "street food", "ristorante"]

NUTRIENT_FIELDS = [
    ("calorie", "Calorie (kcal)"), ("proteine", "Proteine (g)"), ("grassi", "Grassi (g)"),
    ("carboidrati", "Carboidrati (g)"), ("zinco", "Zinco (mg)"), ("vitamina_d", "Vitamina D (mcg)"),
    ("magnesio", "Magnesio (mg)"), ("grassi_saturi", "Grassi saturi (g)"), ("omega3", "Omega-3 (mg)"),
]


class NutritionSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        section_title(self, "Nutrizione")

        tabs = ctk.CTkTabview(self, fg_color=theme.BG_PANEL,
                              segmented_button_selected_color=theme.ACCENT,
                              segmented_button_selected_hover_color=theme.ACCENT_HOVER)
        tabs.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))
        self.tab_diary = tabs.add("Diario")
        self.tab_exp = tabs.add("Esperienze gastronomiche")

        self._build_diary(self.tab_diary)
        self._build_experiences(self.tab_exp)
        self.refresh()

    # ------------------------------------------------------------- DIARIO

    def _build_diary(self, parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True)
        self._diary_scroll = scroll

        # KPI
        kpi = ctk.CTkFrame(scroll, fg_color="transparent")
        kpi.pack(fill="x", pady=(0, theme.PAD))
        kpi.grid_columnconfigure((0, 1), weight=1)

        progress_card = Card(kpi, title="Obiettivo giornaliero")
        progress_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.PAD))
        inner = ctk.CTkFrame(progress_card, fg_color="transparent")
        inner.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        self.cal_row = ProgressRow(inner, "Calorie")
        self.cal_row.pack(fill="x", pady=(4, 8))
        self.prot_row = ProgressRow(inner, "Proteine")
        self.prot_row.pack(fill="x", pady=(0, 8))
        self.alert_label = ctk.CTkLabel(inner, text="", font=theme.FONT_BODY, text_color=theme.RED)
        self.alert_label.pack(anchor="w")

        self.prot_kg_box = StatBox(kpi, "proteine / kg peso corporeo")
        self.prot_kg_box.grid(row=0, column=1, sticky="nsew")

        # Input pasto
        form_card = Card(scroll, title="Aggiungi pasto")
        form_card.pack(fill="x", pady=(0, theme.PAD))
        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        top = ctk.CTkFrame(form, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))
        self.food_entry = ctk.CTkEntry(top, placeholder_text="Alimento (es. petto di pollo)",
                                       font=theme.FONT_BODY, width=280)
        self.food_entry.pack(side="left", padx=(0, 8))
        self.qty_entry = ctk.CTkEntry(top, placeholder_text="Quantità (es. 200g)",
                                      font=theme.FONT_BODY, width=160)
        self.qty_entry.pack(side="left", padx=(0, 8))
        self.ai_btn = primary_button(top, "Compila con AI", self._ai_lookup)
        self.ai_btn.pack(side="left")
        self.ai_status = ctk.CTkLabel(top, text="", font=theme.FONT_SMALL, text_color=theme.TEXT_DIM)
        self.ai_status.pack(side="left", padx=10)

        grid = ctk.CTkFrame(form, fg_color="transparent")
        grid.pack(fill="x", pady=(0, 10))
        self.nutrient_entries = {}
        for i, (key, label) in enumerate(NUTRIENT_FIELDS):
            col, row_i = i % 3, i // 3
            cell = ctk.CTkFrame(grid, fg_color="transparent")
            cell.grid(row=row_i, column=col, sticky="ew", padx=(0, 14), pady=4)
            grid.grid_columnconfigure(col, weight=1)
            ctk.CTkLabel(cell, text=label, font=theme.FONT_SMALL,
                         text_color=theme.TEXT_DIM).pack(anchor="w")
            entry = ctk.CTkEntry(cell, font=theme.FONT_BODY, height=30)
            entry.insert(0, "0")
            entry.pack(fill="x")
            self.nutrient_entries[key] = entry

        bottom = ctk.CTkFrame(form, fg_color="transparent")
        bottom.pack(fill="x")
        ctk.CTkLabel(bottom, text="Contesto", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(side="left", padx=(0, 6))
        self.context_menu = ctk.CTkOptionMenu(bottom, values=CONTESTI, fg_color=theme.BG_HOVER,
                                              button_color=theme.BG_HOVER, font=theme.FONT_BODY)
        self.context_menu.pack(side="left", padx=(0, 16))
        ctk.CTkLabel(bottom, text="Qualità percepita", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(side="left", padx=(0, 6))
        self.quality_slider = Slider1to10(bottom, initial=7, width=200)
        self.quality_slider.pack(side="left", padx=(0, 16))
        primary_button(bottom, "Salva pasto", self._save_meal).pack(side="right")

        # Pasti di oggi
        self.meals_card = Card(scroll, title="Pasti di oggi")
        self.meals_card.pack(fill="x", pady=(0, theme.PAD))
        self.meals_list = ctk.CTkFrame(self.meals_card, fg_color="transparent")
        self.meals_list.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        # Grafico surplus/deficit settimanale
        chart_card = Card(scroll, title="Surplus / deficit — ultimi 7 giorni")
        chart_card.pack(fill="x", pady=(0, theme.PAD))
        self.week_chart = EmbeddedChart(chart_card, height=280,
                                        interactive_builder=self._build_week_plotly,
                                        interactive_title="Surplus / deficit settimanale")
        self.week_chart.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

    def _ai_lookup(self):
        alimento = self.food_entry.get().strip()
        quantita = self.qty_entry.get().strip()
        if not alimento or not quantita:
            self.app.toast("Inserisci alimento e quantità prima di chiamare l'AI.", "error")
            return
        self.ai_btn.configure(state="disabled")
        self.ai_status.configure(text="Interrogo Gemini…")
        run_async(self,
                  lambda: gemini_client.nutrition_lookup(quantita, alimento),
                  self._on_ai_success, self._on_ai_error)

    def _on_ai_success(self, values):
        for key, entry in self.nutrient_entries.items():
            entry.delete(0, "end")
            entry.insert(0, f"{values[key]:g}")
        self.ai_btn.configure(state="normal")
        self.ai_status.configure(text="Valori stimati — correggili se serve.")

    def _on_ai_error(self, e):
        self.ai_btn.configure(state="normal")
        self.ai_status.configure(text="")
        msg = str(e) if isinstance(e, GeminiError) else f"Errore inatteso: {e}"
        self.app.toast(msg, "error")

    def _save_meal(self):
        alimento = self.food_entry.get().strip()
        quantita = self.qty_entry.get().strip()
        if not alimento or not quantita:
            self.app.toast("Alimento e quantità sono obbligatori.", "error")
            return
        values = {}
        for key, entry in self.nutrient_entries.items():
            try:
                values[key] = float(entry.get().strip().replace(",", ".") or 0)
            except ValueError:
                self.app.toast(f"Valore non numerico nel campo '{key}'.", "error")
                return
        repo.add_meal({
            "date": repo.today(), "time": datetime.now().strftime("%H:%M"),
            "nome": alimento, "quantita": quantita, **values,
            "contesto": self.context_menu.get(), "qualita": self.quality_slider.get(),
        })
        self.food_entry.delete(0, "end")
        self.qty_entry.delete(0, "end")
        for entry in self.nutrient_entries.values():
            entry.delete(0, "end")
            entry.insert(0, "0")
        self.ai_status.configure(text="")
        self.app.toast("Pasto salvato.", "success")
        self.refresh()

    def _build_week_plotly(self):
        import plotly.graph_objects as go
        data = nutrition_logic.weekly_surplus(self.app.config_data)
        if not data:
            return None
        fig = go.Figure()
        dates = [d["date"][5:] for d in data]
        fig.add_bar(x=dates, y=[d["delta"] for d in data], name="Delta giornaliero",
                    marker_color=[theme.GREEN if d["delta"] >= 0 else theme.RED for d in data])
        fig.add_scatter(x=dates, y=[d["cumulativo"] for d in data], name="Cumulativo",
                        mode="lines+markers", line={"color": theme.ACCENT, "width": 3})
        return plotly_layout(fig, "Surplus / deficit calorico — 7 giorni")

    # --------------------------------------------------------- ESPERIENZE

    def _build_experiences(self, parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        note = ctk.CTkLabel(scroll, text="Questa sottosezione è privata: non viene mai inviata all'AI Coach.",
                            font=theme.FONT_SMALL, text_color=theme.TEXT_FAINT)
        note.pack(anchor="w", pady=(0, 8))

        form_card = Card(scroll, title="Nuova esperienza")
        form_card.pack(fill="x", pady=(0, theme.PAD))
        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.exp_desc = ctk.CTkTextbox(form, height=80, font=theme.FONT_BODY,
                                       fg_color=theme.BG_HOVER, wrap="word")
        self.exp_desc.pack(fill="x", pady=(0, 8))
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x")
        self.exp_place = ctk.CTkEntry(row, placeholder_text="Luogo", font=theme.FONT_BODY, width=240)
        self.exp_place.pack(side="left", padx=(0, 16))
        ctk.CTkLabel(row, text="Voto", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(side="left", padx=(0, 6))
        self.exp_vote = Slider1to10(row, initial=8, width=180)
        self.exp_vote.pack(side="left")
        primary_button(row, "Salva esperienza", self._save_experience).pack(side="right")

        self.exp_list_card = Card(scroll, title="Esperienze memorabili")
        self.exp_list_card.pack(fill="x", pady=(0, theme.PAD))
        self.exp_list = ctk.CTkFrame(self.exp_list_card, fg_color="transparent")
        self.exp_list.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

    def _save_experience(self):
        desc = self.exp_desc.get("1.0", "end").strip()
        if not desc:
            self.app.toast("Scrivi una descrizione dell'esperienza.", "error")
            return
        repo.add_food_experience(repo.today(), desc, self.exp_place.get().strip(), self.exp_vote.get())
        self.exp_desc.delete("1.0", "end")
        self.exp_place.delete(0, "end")
        self.app.toast("Esperienza salvata.", "success")
        self._refresh_experiences()

    def _refresh_experiences(self):
        for child in self.exp_list.winfo_children():
            child.destroy()
        experiences = repo.get_food_experiences()
        if not experiences:
            ctk.CTkLabel(self.exp_list, text="Nessuna esperienza registrata.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
            return
        for exp in experiences[:50]:
            row = ctk.CTkFrame(self.exp_list, fg_color=theme.BG_HOVER, corner_radius=8)
            row.pack(fill="x", pady=3)
            head = ctk.CTkFrame(row, fg_color="transparent")
            head.pack(fill="x", padx=10, pady=(8, 0))
            place = f" · {exp['luogo']}" if exp["luogo"] else ""
            ctk.CTkLabel(head, text=f"{exp['date']}{place}", font=theme.FONT_SMALL,
                         text_color=theme.TEXT_DIM).pack(side="left")
            ctk.CTkLabel(head, text=f"★ {exp['voto']}/10", font=theme.FONT_SMALL,
                         text_color=theme.YELLOW).pack(side="left", padx=10)
            ghost_button(head, "✕", lambda i=exp["id"]: self._delete_experience(i),
                         width=28, height=24).pack(side="right")
            ctk.CTkLabel(row, text=exp["descrizione"], font=theme.FONT_BODY, text_color=theme.TEXT,
                         wraplength=820, justify="left").pack(anchor="w", padx=10, pady=(2, 8))

    def _delete_experience(self, exp_id):
        repo.delete_food_experience(exp_id)
        self._refresh_experiences()

    # -------------------------------------------------------------- REFRESH

    def refresh(self):
        summary = nutrition_logic.today_summary(self.app.config_data)
        totals = summary["totals"]

        cal_color = theme.RED if summary["under_alert"] else theme.GREEN
        self.cal_row.update_progress(
            summary["cal_fraction"],
            f"{totals['calorie']:.0f} / {summary['goal_cal']} kcal", cal_color)
        self.prot_row.update_progress(
            summary["prot_fraction"],
            f"{totals['proteine']:.0f} / {summary['goal_prot']} g", theme.ACCENT)
        if summary["under_alert"]:
            self.alert_label.configure(
                text=f"⚠ Sotto {nutrition_logic.CALORIE_ALERT_THRESHOLD} kcal — mangia di più.")
        else:
            self.alert_label.configure(text="")
        self.prot_kg_box.set(f"{summary['prot_per_kg']:.2f} g/kg")

        # lista pasti
        for child in self.meals_list.winfo_children():
            child.destroy()
        meals = repo.get_meals(repo.today())
        if not meals:
            ctk.CTkLabel(self.meals_list, text="Nessun pasto registrato oggi.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
        for meal in meals:
            row = ctk.CTkFrame(self.meals_list, fg_color=theme.BG_HOVER, corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=meal["time"], font=theme.FONT_SMALL, text_color=theme.TEXT_DIM,
                         width=46).pack(side="left", padx=(10, 4), pady=8)
            ctk.CTkLabel(row, text=f"{meal['nome']} — {meal['quantita']}", font=theme.FONT_BODY,
                         text_color=theme.TEXT).pack(side="left", padx=4)
            ctk.CTkLabel(row,
                         text=f"{meal['calorie']:.0f} kcal · P {meal['proteine']:.0f}g · {meal['contesto']}",
                         font=theme.FONT_SMALL, text_color=theme.TEXT_DIM).pack(side="left", padx=10)
            ghost_button(row, "✕", lambda i=meal["id"]: self._delete_meal(i),
                         width=28, height=24).pack(side="right", padx=8)

        # grafico settimanale
        data = nutrition_logic.weekly_surplus(self.app.config_data)
        if data:
            self.week_chart.render(lambda fig: self._draw_week(fig, data))
        else:
            self.week_chart.show_empty("Registra pasti per vedere il grafico settimanale")

        self._refresh_experiences()

    def _delete_meal(self, meal_id):
        repo.delete_meal(meal_id)
        self.refresh()

    def _draw_week(self, fig, data):
        ax = fig.add_subplot(111)
        style_axes(ax)
        dates = [d["date"][5:] for d in data]
        deltas = [d["delta"] for d in data]
        colors = [theme.GREEN if d >= 0 else theme.RED for d in deltas]
        ax.bar(dates, deltas, color=colors, width=0.55, label="Delta giornaliero")
        ax.plot(dates, [d["cumulativo"] for d in data], color=theme.ACCENT, marker="o",
                linewidth=2.2, label="Cumulativo")
        ax.axhline(0, color=theme.TEXT_FAINT, linewidth=0.8)
        ax.legend(facecolor=theme.BG_CARD, edgecolor=theme.BORDER,
                  labelcolor=theme.TEXT_DIM, fontsize=9)
        fig.tight_layout()
