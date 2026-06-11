"""Sezione Sonno: registrazione notte e grafico 30 giorni."""
import customtkinter as ctk

from database import repositories as repo
from logic.sleep import format_duration, sleep_duration_minutes
from ui import theme
from ui.charts import EmbeddedChart, plotly_layout, style_axes
from ui.widgets import Card, Slider1to10, StatBox, primary_button, section_title


class SleepSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        section_title(self, "Sonno")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        top = ctk.CTkFrame(scroll, fg_color="transparent")
        top.pack(fill="x", pady=(0, theme.PAD))
        top.grid_columnconfigure(0, weight=3)
        top.grid_columnconfigure(1, weight=1)

        form_card = Card(top, title=f"Notte appena trascorsa — {repo.today()}")
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.PAD))
        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        row1 = ctk.CTkFrame(form, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(row1, text="Addormentamento", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(side="left", padx=(0, 6))
        self.start_entry = ctk.CTkEntry(row1, width=80, font=theme.FONT_BODY, placeholder_text="23:30")
        self.start_entry.pack(side="left", padx=(0, 16))
        ctk.CTkLabel(row1, text="Sveglia", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(side="left", padx=(0, 6))
        self.end_entry = ctk.CTkEntry(row1, width=80, font=theme.FONT_BODY, placeholder_text="07:30")
        self.end_entry.pack(side="left", padx=(0, 16))
        self.duration_label = ctk.CTkLabel(row1, text="Durata: —", font=theme.FONT_BODY,
                                           text_color=theme.ACCENT)
        self.duration_label.pack(side="left")
        for entry in (self.start_entry, self.end_entry):
            entry.bind("<KeyRelease>", lambda _e: self._update_duration())

        row2 = ctk.CTkFrame(form, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(row2, text="Qualità", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(side="left", padx=(0, 6))
        self.quality = Slider1to10(row2, initial=7, width=220)
        self.quality.pack(side="left", padx=(0, 16))
        self.note_entry = ctk.CTkEntry(row2, placeholder_text="note", font=theme.FONT_BODY)
        self.note_entry.pack(side="left", fill="x", expand=True)

        primary_button(form, "Salva notte", self._save).pack(anchor="w")

        self.avg_box = StatBox(top, "media ultimi 7 giorni")
        self.avg_box.grid(row=0, column=1, sticky="nsew")

        chart_card = Card(scroll, title="Qualità e durata — ultimi 30 giorni")
        chart_card.pack(fill="x", pady=(0, theme.PAD))
        self.chart = EmbeddedChart(chart_card, height=300,
                                   interactive_builder=self._build_plotly,
                                   interactive_title="Sonno — 30 giorni")
        self.chart.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.refresh()

    def _update_duration(self):
        minutes = sleep_duration_minutes(self.start_entry.get(), self.end_entry.get())
        self.duration_label.configure(text=f"Durata: {format_duration(minutes)}")

    def _save(self):
        minutes = sleep_duration_minutes(self.start_entry.get(), self.end_entry.get())
        if minutes is None:
            self.app.toast("Orari non validi: usa il formato hh:mm (es. 23:30).", "error")
            return
        repo.upsert_sleep(repo.today(), self.start_entry.get().strip(), self.end_entry.get().strip(),
                          minutes, self.quality.get(), self.note_entry.get().strip())
        self.app.toast(f"Notte salvata: {format_duration(minutes)}.", "success")
        self.refresh()

    def refresh(self):
        existing = repo.get_sleep(repo.today())
        if existing:
            self.start_entry.delete(0, "end")
            self.start_entry.insert(0, existing["ora_addormentamento"])
            self.end_entry.delete(0, "end")
            self.end_entry.insert(0, existing["ora_sveglia"])
            self.quality.set(existing["qualita"])
            self.note_entry.delete(0, "end")
            self.note_entry.insert(0, existing["note"])
            self._update_duration()

        week = repo.get_sleep_range(repo.days_ago(6), repo.today())
        if week:
            avg = sum(r["durata_min"] for r in week) / len(week)
            color = theme.RED if avg < 7 * 60 else theme.GREEN
            self.avg_box.set(format_duration(avg), color)
        else:
            self.avg_box.set("—")

        month = repo.get_sleep_range(repo.days_ago(29), repo.today())
        if month:
            self.chart.render(lambda fig: self._draw_chart(fig, month))
        else:
            self.chart.show_empty("Registra le notti per vedere il grafico")

    def _draw_chart(self, fig, rows):
        ax = fig.add_subplot(111)
        style_axes(ax)
        dates = [r["date"][5:] for r in rows]
        hours = [r["durata_min"] / 60 for r in rows]
        quality = [r["qualita"] for r in rows]
        ax.bar(dates, hours, color=theme.ACCENT, width=0.55, alpha=0.75, label="Durata (h)")
        ax.axhline(7, color=theme.ORANGE, linewidth=0.9, linestyle="--", alpha=0.7)
        ax.set_ylabel("Ore")
        ax2 = ax.twinx()
        ax2.plot(dates, quality, color=theme.GREEN, marker="o", linewidth=2, label="Qualità")
        ax2.set_ylim(0, 10.5)
        ax2.tick_params(colors=theme.TEXT_DIM, labelsize=9)
        ax2.set_ylabel("Qualità", color=theme.TEXT_DIM)
        for spine in ax2.spines.values():
            spine.set_color(theme.BORDER)
        if len(dates) > 10:
            ax.tick_params(axis="x", rotation=45)
        lines = ax.get_legend_handles_labels()
        lines2 = ax2.get_legend_handles_labels()
        ax.legend(lines[0] + lines2[0], lines[1] + lines2[1], facecolor=theme.BG_CARD,
                  edgecolor=theme.BORDER, labelcolor=theme.TEXT_DIM, fontsize=9)
        fig.tight_layout()

    def _build_plotly(self):
        import plotly.graph_objects as go
        rows = repo.get_sleep_range(repo.days_ago(29), repo.today())
        if not rows:
            return None
        dates = [r["date"] for r in rows]
        fig = go.Figure()
        fig.add_bar(x=dates, y=[r["durata_min"] / 60 for r in rows], name="Durata (h)",
                    marker_color=theme.ACCENT, opacity=0.8)
        fig.add_scatter(x=dates, y=[r["qualita"] for r in rows], name="Qualità (1-10)",
                        mode="lines+markers", line={"color": theme.GREEN, "width": 3}, yaxis="y2")
        fig.update_layout(yaxis2={"overlaying": "y", "side": "right", "range": [0, 10.5]})
        return plotly_layout(fig, "Sonno — ultimi 30 giorni")
