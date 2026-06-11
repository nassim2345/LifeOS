"""Dashboard: punteggio composito, confronto settimanale, heatmap routine, alert, record."""
import calendar
from datetime import date, timedelta

import customtkinter as ctk
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from database import repositories as repo
from logic import scoring
from ui import theme
from ui.charts import EmbeddedChart, plotly_layout, style_axes
from ui.widgets import Card, section_title

_HEAT_CMAP = LinearSegmentedColormap.from_list(
    "lifeos", [theme.BG_HOVER, "#1d4a2f", "#27693f", "#33945a", theme.GREEN])


class DashboardSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        section_title(self, "Dashboard")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))

        top = ctk.CTkFrame(scroll, fg_color="transparent")
        top.pack(fill="x", pady=(0, theme.PAD))
        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=2)

        # punteggio
        score_card = Card(top, title="Punteggio di oggi")
        score_card.grid(row=0, column=0, sticky="nsew", padx=(0, theme.PAD))
        self.score_label = ctk.CTkLabel(score_card, text="—",
                                        font=(theme.FONT_FAMILY, 56, "bold"),
                                        text_color=theme.ACCENT)
        self.score_label.pack(pady=(4, 0))
        ctk.CTkLabel(score_card, text="su 100", font=theme.FONT_SMALL,
                     text_color=theme.TEXT_FAINT).pack(pady=(0, 8))
        self.breakdown_frame = ctk.CTkFrame(score_card, fg_color="transparent")
        self.breakdown_frame.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        # alert + record
        right = ctk.CTkFrame(top, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        alerts_card = Card(right, title="Alert")
        alerts_card.pack(fill="x")
        self.alerts_frame = ctk.CTkFrame(alerts_card, fg_color="transparent")
        self.alerts_frame.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))
        records_card = Card(right, title="Record personali")
        records_card.pack(fill="x", pady=(theme.PAD, 0))
        self.records_frame = ctk.CTkFrame(records_card, fg_color="transparent")
        self.records_frame.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        # confronto settimanale
        week_card = Card(scroll, title="Questa settimana vs precedente")
        week_card.pack(fill="x", pady=(0, theme.PAD))
        self.week_chart = EmbeddedChart(week_card, height=300,
                                        interactive_builder=self._build_week_plotly,
                                        interactive_title="Confronto settimanale")
        self.week_chart.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        # heatmap
        heat_card = Card(scroll, title="Consistenza routine — mese corrente")
        heat_card.pack(fill="x", pady=(0, theme.PAD))
        self.heatmap = EmbeddedChart(heat_card, height=190)
        self.heatmap.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.refresh()

    def refresh(self):
        config = self.app.config_data
        result = scoring.daily_score(repo.today(), config)
        score = result["score"]
        color = theme.GREEN if score >= 70 else (theme.ORANGE if score >= 40 else theme.RED)
        self.score_label.configure(text=str(score), text_color=color)

        for child in self.breakdown_frame.winfo_children():
            child.destroy()
        for comp in result["breakdown"]:
            row = ctk.CTkFrame(self.breakdown_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=comp["label"], font=theme.FONT_SMALL,
                         text_color=theme.TEXT_DIM, width=110, anchor="w").pack(side="left")
            bar = ctk.CTkProgressBar(row, height=8, corner_radius=4,
                                     fg_color=theme.BG_HOVER, progress_color=theme.ACCENT)
            bar.set(comp["fraction"])
            bar.pack(side="left", fill="x", expand=True, padx=6)
            ctk.CTkLabel(row, text=f"{comp['points']:.0f}/{comp['weight']}",
                         font=theme.FONT_SMALL, text_color=theme.TEXT_FAINT,
                         width=44, anchor="e").pack(side="left")

        # alert
        for child in self.alerts_frame.winfo_children():
            child.destroy()
        alerts = scoring.smart_alerts(config)
        if not alerts:
            ctk.CTkLabel(self.alerts_frame, text="Nessun alert. Tutto in linea.",
                         font=theme.FONT_BODY, text_color=theme.GREEN).pack(anchor="w")
        for text, level in alerts:
            color = theme.RED if level == "critico" else theme.ORANGE
            ctk.CTkLabel(self.alerts_frame, text=f"⚠ {text}", font=theme.FONT_BODY,
                         text_color=color, wraplength=560, justify="left").pack(anchor="w", pady=1)

        # record
        for child in self.records_frame.winfo_children():
            child.destroy()
        records = scoring.personal_records(config)
        if not records:
            ctk.CTkLabel(self.records_frame, text="Ancora nessun record: accumula dati.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
        for label, value in records:
            row = ctk.CTkFrame(self.records_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=label, font=theme.FONT_SMALL, text_color=theme.TEXT_DIM,
                         width=190, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=value, font=theme.FONT_BODY,
                         text_color=theme.TEXT).pack(side="left")

        # confronto settimanale
        self._week_data = (scoring.week_metrics(1, config), scoring.week_metrics(0, config))
        if any(v for v in self._week_data[1].values()):
            self.week_chart.render(self._draw_week_chart)
        else:
            self.week_chart.show_empty("Nessun dato questa settimana")

        # heatmap
        self.heatmap.render(self._draw_heatmap)

    def _draw_week_chart(self, fig):
        prev, curr = self._week_data
        labels = list(curr.keys())
        ax = fig.add_subplot(111)
        style_axes(ax)
        x = np.arange(len(labels))
        # normalizza ogni metrica sul max delle due settimane per renderle confrontabili
        prev_n, curr_n = [], []
        for k in labels:
            m = max(prev[k], curr[k]) or 1
            prev_n.append(prev[k] / m)
            curr_n.append(curr[k] / m)
        ax.bar(x - 0.18, prev_n, width=0.32, color=theme.TEXT_FAINT, label="Settimana scorsa")
        ax.bar(x + 0.18, curr_n, width=0.32, color=theme.ACCENT, label="Questa settimana")
        for i, k in enumerate(labels):
            ax.text(i - 0.18, prev_n[i] + 0.03, f"{prev[k]:.0f}", ha="center",
                    color=theme.TEXT_FAINT, fontsize=8)
            ax.text(i + 0.18, curr_n[i] + 0.03, f"{curr[k]:.0f}", ha="center",
                    color=theme.TEXT, fontsize=8)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=8)
        ax.set_yticks([])
        ax.set_ylim(0, 1.18)
        ax.legend(facecolor=theme.BG_CARD, edgecolor=theme.BORDER,
                  labelcolor=theme.TEXT_DIM, fontsize=9)
        fig.tight_layout()

    def _build_week_plotly(self):
        import plotly.graph_objects as go
        prev, curr = self._week_data
        labels = list(curr.keys())
        fig = go.Figure()
        fig.add_bar(x=labels, y=[prev[k] for k in labels], name="Settimana scorsa",
                    marker_color=theme.TEXT_FAINT)
        fig.add_bar(x=labels, y=[curr[k] for k in labels], name="Questa settimana",
                    marker_color=theme.ACCENT)
        fig.update_layout(barmode="group")
        return plotly_layout(fig, "Confronto settimanale (valori reali)")

    def _draw_heatmap(self, fig):
        data, first, today = scoring.month_heatmap_data()
        n_days = calendar.monthrange(first.year, first.month)[1]
        # griglia: righe = giorni settimana (Lun-Dom), colonne = settimane del mese
        first_weekday = first.weekday()
        n_weeks = (first_weekday + n_days + 6) // 7
        grid = np.full((7, n_weeks), np.nan)
        for day_num in range(1, n_days + 1):
            d = first.replace(day=day_num)
            col = (first_weekday + day_num - 1) // 7
            row = d.weekday()
            if d > today:
                continue
            grid[row, col] = data.get(d.isoformat(), 0.0)

        ax = fig.add_subplot(111)
        ax.set_facecolor(theme.BG_CARD)
        masked = np.ma.masked_invalid(grid)
        cmap = _HEAT_CMAP.copy()
        cmap.set_bad(theme.BG_CARD)
        ax.imshow(masked, cmap=cmap, vmin=0, vmax=1, aspect="auto")
        ax.set_yticks(range(7))
        ax.set_yticklabels(["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"],
                           fontsize=8, color=theme.TEXT_DIM)
        ax.set_xticks(range(n_weeks))
        ax.set_xticklabels([f"Sett. {i+1}" for i in range(n_weeks)],
                           fontsize=8, color=theme.TEXT_DIM)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0)
        # bordi celle
        for i in range(8):
            ax.axhline(i - 0.5, color=theme.BG_CARD, linewidth=3)
        for j in range(n_weeks + 1):
            ax.axvline(j - 0.5, color=theme.BG_CARD, linewidth=3)
        fig.tight_layout()
