"""Sezione Umore ed Energia: check-in mattina/sera e grafico 30 giorni."""
import customtkinter as ctk

from database import repositories as repo
from ui import theme
from ui.charts import EmbeddedChart, plotly_layout, style_axes
from ui.widgets import Card, Slider1to10, primary_button, section_title

METRICS = [("umore", "Umore", theme.ACCENT), ("energia", "Energia", theme.GREEN),
           ("stress", "Stress", theme.RED)]


class CheckinForm(ctk.CTkFrame):
    """Form di check-in per un momento della giornata."""

    def __init__(self, master, app, momento, on_saved):
        super().__init__(master, fg_color=theme.BG_CARD, corner_radius=theme.RADIUS)
        self.app = app
        self.momento = momento
        self.on_saved = on_saved

        ctk.CTkLabel(self, text=momento.capitalize(), font=theme.FONT_SUBTITLE,
                     text_color=theme.TEXT).pack(anchor="w", padx=theme.PAD, pady=(theme.PAD, 4))
        self.sliders = {}
        for key, label, _ in METRICS:
            row = ctk.CTkFrame(self, fg_color="transparent")
            row.pack(fill="x", padx=theme.PAD, pady=2)
            ctk.CTkLabel(row, text=label, font=theme.FONT_SMALL, text_color=theme.TEXT_DIM,
                         width=70, anchor="w").pack(side="left")
            slider = Slider1to10(row, initial=5)
            slider.pack(side="left", fill="x", expand=True)
            self.sliders[key] = slider
        self.note = ctk.CTkEntry(self, placeholder_text="nota libera", font=theme.FONT_BODY)
        self.note.pack(fill="x", padx=theme.PAD, pady=(8, 8))
        primary_button(self, f"Salva check-in {momento}", self._save).pack(
            anchor="w", padx=theme.PAD, pady=(0, theme.PAD))

    def load(self):
        existing = repo.get_mood(repo.today(), self.momento)
        if existing:
            for key, _, _ in METRICS:
                self.sliders[key].set(existing[key])
            self.note.delete(0, "end")
            self.note.insert(0, existing["nota"])

    def _save(self):
        repo.upsert_mood(repo.today(), self.momento,
                         self.sliders["umore"].get(), self.sliders["energia"].get(),
                         self.sliders["stress"].get(), self.note.get().strip())
        self.app.toast(f"Check-in {self.momento} salvato.", "success")
        self.on_saved()


class MoodSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        section_title(self, "Umore ed Energia")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        forms = ctk.CTkFrame(scroll, fg_color="transparent")
        forms.pack(fill="x", pady=(0, theme.PAD))
        forms.grid_columnconfigure((0, 1), weight=1)
        self.morning = CheckinForm(forms, app, "mattina", self.refresh)
        self.morning.grid(row=0, column=0, sticky="nsew", padx=(0, theme.PAD))
        self.evening = CheckinForm(forms, app, "sera", self.refresh)
        self.evening.grid(row=0, column=1, sticky="nsew")

        chart_card = Card(scroll, title="Andamento — ultimi 30 giorni (media mattina/sera)")
        chart_card.pack(fill="x", pady=(0, theme.PAD))
        self.chart = EmbeddedChart(chart_card, height=300,
                                   interactive_builder=self._build_plotly,
                                   interactive_title="Umore, energia, stress — 30 giorni")
        self.chart.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.refresh()

    @staticmethod
    def _daily_averages(rows):
        """Media mattina/sera per giorno: {date: {umore, energia, stress}}."""
        by_day = {}
        for r in rows:
            by_day.setdefault(r["date"], []).append(r)
        result = {}
        for day, entries in sorted(by_day.items()):
            result[day] = {key: sum(e[key] for e in entries) / len(entries)
                           for key, _, _ in METRICS}
        return result

    def refresh(self):
        self.morning.load()
        self.evening.load()
        rows = repo.get_mood_range(repo.days_ago(29), repo.today())
        if rows:
            data = self._daily_averages(rows)
            self.chart.render(lambda fig: self._draw_chart(fig, data))
        else:
            self.chart.show_empty("Fai i check-in per vedere l'andamento")

    def _draw_chart(self, fig, data):
        ax = fig.add_subplot(111)
        style_axes(ax)
        dates = [d[5:] for d in data]
        for key, label, color in METRICS:
            ax.plot(dates, [v[key] for v in data.values()], color=color, marker="o",
                    markersize=3.5, linewidth=2, label=label)
        ax.set_ylim(0, 10.5)
        if len(dates) > 10:
            ax.tick_params(axis="x", rotation=45)
        ax.legend(facecolor=theme.BG_CARD, edgecolor=theme.BORDER,
                  labelcolor=theme.TEXT_DIM, fontsize=9)
        fig.tight_layout()

    def _build_plotly(self):
        import plotly.graph_objects as go
        rows = repo.get_mood_range(repo.days_ago(29), repo.today())
        if not rows:
            return None
        data = self._daily_averages(rows)
        dates = list(data)
        fig = go.Figure()
        for key, label, color in METRICS:
            fig.add_scatter(x=dates, y=[v[key] for v in data.values()], name=label,
                            mode="lines+markers", line={"color": color, "width": 3})
        fig.update_layout(yaxis={"range": [0, 10.5]})
        return plotly_layout(fig, "Umore, energia, stress — 30 giorni")
