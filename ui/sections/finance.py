"""Sezione Finanze: spese, budget, grafico a torta, consigli AI."""
import customtkinter as ctk

from api import gemini_client
from api.gemini_client import GeminiError
from database import repositories as repo
from logic import finance as finance_logic
from ui import theme
from ui.charts import EmbeddedChart, plotly_layout
from ui.widgets import (Card, ProgressRow, ghost_button, primary_button,
                        run_async, section_title)

CATEGORIES = ["cibo", "trasporti", "svago", "abbigliamento", "tecnologia",
              "istruzione", "salute", "altro"]


class FinanceSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        section_title(self, "Finanze")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        # Budget + nuova spesa
        top = ctk.CTkFrame(scroll, fg_color="transparent")
        top.pack(fill="x", pady=(0, theme.PAD))
        top.grid_columnconfigure((0, 1), weight=1)

        budget_card = Card(top, title="Mese corrente")
        budget_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.PAD))
        binner = ctk.CTkFrame(budget_card, fg_color="transparent")
        binner.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        self.budget_row = ProgressRow(binner, "Spesa vs budget")
        self.budget_row.pack(fill="x", pady=(4, 6))
        self.budget_note = ctk.CTkLabel(binner, text="", font=theme.FONT_SMALL,
                                        text_color=theme.TEXT_DIM)
        self.budget_note.pack(anchor="w")

        form_card = Card(top, title="Nuova spesa")
        form_card.grid(row=0, column=1, sticky="nsew")
        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        row1 = ctk.CTkFrame(form, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 6))
        self.amount_entry = ctk.CTkEntry(row1, placeholder_text="Importo €",
                                         font=theme.FONT_BODY, width=110)
        self.amount_entry.pack(side="left", padx=(0, 8))
        self.cat_menu = ctk.CTkOptionMenu(row1, values=CATEGORIES, fg_color=theme.BG_HOVER,
                                          button_color=theme.BG_HOVER, font=theme.FONT_BODY)
        self.cat_menu.pack(side="left")
        self.note_entry = ctk.CTkEntry(form, placeholder_text="nota", font=theme.FONT_BODY)
        self.note_entry.pack(fill="x", pady=(0, 8))
        primary_button(form, "Aggiungi spesa", self._add_expense).pack(anchor="w")

        # Torta + lista
        mid = ctk.CTkFrame(scroll, fg_color="transparent")
        mid.pack(fill="x", pady=(0, theme.PAD))
        mid.grid_columnconfigure(0, weight=1)
        mid.grid_columnconfigure(1, weight=1)

        pie_card = Card(mid, title="Spese per categoria — mese corrente")
        pie_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.PAD))
        self.pie_chart = EmbeddedChart(pie_card, height=280,
                                       interactive_builder=self._build_pie_plotly,
                                       interactive_title="Spese per categoria")
        self.pie_chart.pack(fill="both", expand=True, padx=theme.PAD, pady=(0, theme.PAD))

        list_card = Card(mid, title="Ultime spese")
        list_card.grid(row=0, column=1, sticky="nsew")
        self.expense_list = ctk.CTkScrollableFrame(list_card, fg_color="transparent", height=260)
        self.expense_list.pack(fill="both", expand=True, padx=theme.PAD, pady=(0, theme.PAD))

        # Consigli AI
        advice_card = Card(scroll, title="Educazione finanziaria")
        advice_card.pack(fill="x", pady=(0, theme.PAD))
        advice_inner = ctk.CTkFrame(advice_card, fg_color="transparent")
        advice_inner.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        btn_row = ctk.CTkFrame(advice_inner, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 8))
        self.advice_btn = primary_button(btn_row, "Consigli finanziari", self._get_advice)
        self.advice_btn.pack(side="left")
        self.save_advice_btn = ghost_button(btn_row, "Salva", self._save_advice, width=80)
        self.advice_status = ctk.CTkLabel(btn_row, text="", font=theme.FONT_SMALL,
                                          text_color=theme.TEXT_DIM)
        self.advice_status.pack(side="left", padx=10)
        self.advice_box = ctk.CTkTextbox(advice_inner, height=200, font=theme.FONT_BODY,
                                         fg_color=theme.BG_HOVER, wrap="word")
        self._current_advice = None

        self.refresh()

    # --------------------------------------------------------------- SPESE

    def _add_expense(self):
        raw = self.amount_entry.get().strip().replace(",", ".")
        try:
            amount = float(raw)
            if amount <= 0:
                raise ValueError
        except ValueError:
            self.app.toast("Importo non valido.", "error")
            return
        repo.add_expense(repo.today(), amount, self.cat_menu.get(), self.note_entry.get().strip())
        self.amount_entry.delete(0, "end")
        self.note_entry.delete(0, "end")
        self.app.toast("Spesa registrata.", "success")
        self.refresh()

    def refresh(self):
        summary = finance_logic.month_summary(self.app.config_data)
        color = theme.RED if summary["over_budget"] else (
            theme.ORANGE if summary["fraction"] > 0.85 else theme.GREEN)
        budget_text = (f"{summary['total']:.2f}€ / {summary['budget']:.0f}€"
                       if summary["budget"] else f"{summary['total']:.2f}€ (budget non impostato)")
        self.budget_row.update_progress(summary["fraction"], budget_text, color)
        if summary["over_budget"]:
            self.budget_note.configure(text="⚠ Budget mensile superato.", text_color=theme.RED)
        elif not summary["budget"]:
            self.budget_note.configure(text="Imposta il budget mensile in Impostazioni.",
                                       text_color=theme.TEXT_FAINT)
        else:
            rimanente = summary["budget"] - summary["total"]
            self.budget_note.configure(text=f"Rimanenti: {rimanente:.2f}€",
                                       text_color=theme.TEXT_DIM)

        if summary["by_category"]:
            self.pie_chart.render(lambda fig: self._draw_pie(fig, summary["by_category"]))
        else:
            self.pie_chart.show_empty("Nessuna spesa questo mese")

        for child in self.expense_list.winfo_children():
            child.destroy()
        expenses = repo.get_expenses_range(repo.days_ago(29), repo.today())
        if not expenses:
            ctk.CTkLabel(self.expense_list, text="Nessuna spesa negli ultimi 30 giorni.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
        for exp in expenses[:40]:
            row = ctk.CTkFrame(self.expense_list, fg_color=theme.BG_HOVER, corner_radius=8)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=exp["date"][5:], font=theme.FONT_SMALL,
                         text_color=theme.TEXT_DIM, width=46).pack(side="left", padx=(8, 2), pady=6)
            ctk.CTkLabel(row, text=f"{exp['importo']:.2f}€", font=theme.FONT_BODY,
                         text_color=theme.TEXT, width=70, anchor="e").pack(side="left", padx=2)
            nota = f" — {exp['nota']}" if exp["nota"] else ""
            ctk.CTkLabel(row, text=f"{exp['categoria']}{nota}", font=theme.FONT_SMALL,
                         text_color=theme.TEXT_DIM).pack(side="left", padx=6)
            ghost_button(row, "✕", lambda i=exp["id"]: self._delete_expense(i),
                         width=26, height=22).pack(side="right", padx=6)

    def _delete_expense(self, expense_id):
        repo.delete_expense(expense_id)
        self.refresh()

    def _draw_pie(self, fig, by_cat):
        ax = fig.add_subplot(111)
        labels = [r["categoria"] for r in by_cat]
        values = [r["totale"] for r in by_cat]
        colors = [theme.CHART_COLORS[i % len(theme.CHART_COLORS)] for i in range(len(labels))]
        wedges, texts, autotexts = ax.pie(
            values, labels=labels, colors=colors, autopct="%1.0f%%", startangle=90,
            wedgeprops={"edgecolor": theme.BG_CARD, "linewidth": 2},
            textprops={"color": theme.TEXT_DIM, "fontsize": 9})
        for t in autotexts:
            t.set_color(theme.BG)
            t.set_fontsize(8)
        ax.set_facecolor(theme.BG_CARD)
        fig.tight_layout()

    def _build_pie_plotly(self):
        import plotly.graph_objects as go
        summary = finance_logic.month_summary(self.app.config_data)
        if not summary["by_category"]:
            return None
        fig = go.Figure(go.Pie(
            labels=[r["categoria"] for r in summary["by_category"]],
            values=[r["totale"] for r in summary["by_category"]],
            hole=0.35, marker={"colors": theme.CHART_COLORS}))
        return plotly_layout(fig, "Spese per categoria — mese corrente")

    # --------------------------------------------------------- CONSIGLI AI

    def _get_advice(self):
        self.advice_btn.configure(state="disabled")
        self.advice_status.configure(text="Interrogo Gemini…")
        summary = finance_logic.expenses_text_summary()
        budget = self.app.config_data.get("budget_mensile", 0)
        config = self.app.config_data
        run_async(self,
                  lambda: gemini_client.financial_advice(summary, budget, config),
                  self._on_advice, self._on_advice_error)

    def _on_advice(self, text):
        self._current_advice = text
        self.advice_btn.configure(state="normal")
        self.advice_status.configure(text="")
        self.advice_box.pack(fill="x", pady=(0, 8))
        self.advice_box.delete("1.0", "end")
        self.advice_box.insert("1.0", text)
        self.save_advice_btn.pack(side="left", padx=(8, 0))

    def _on_advice_error(self, e):
        self.advice_btn.configure(state="normal")
        self.advice_status.configure(text="")
        msg = str(e) if isinstance(e, GeminiError) else f"Errore inatteso: {e}"
        self.app.toast(msg, "error")

    def _save_advice(self):
        if self._current_advice:
            repo.save_financial_advice(self._current_advice)
            self.app.toast("Consigli salvati nello storico.", "success")
