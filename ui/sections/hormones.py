"""Sezione Ormoni: stime indicative, alert deficit cronico, valori reali da esami."""
import customtkinter as ctk

from database import repositories as repo
from logic import hormones as hormones_logic
from ui import theme
from ui.charts import EmbeddedChart, plotly_layout, style_axes
from ui.widgets import Card, StatBox, ghost_button, primary_button, section_title

SERIES = [("testosterone", "Testosterone", theme.ACCENT),
          ("dht", "DHT", theme.PURPLE),
          ("cortisolo", "Cortisolo", theme.RED)]


class HormonesSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._range_days = 7
        section_title(self, "Ormoni",
                      "Stima indicativa, NON clinica: indice 0-100 della direzione in cui spingono le tue abitudini. "
                      "Solo gli esami del sangue danno valori reali.")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=theme.PAD_LG, pady=(0, theme.PAD))
        self._scroll = scroll

        self.alert_frame = ctk.CTkFrame(scroll, fg_color="#3a1518", corner_radius=theme.RADIUS,
                                        border_width=1, border_color=theme.RED)
        self.alert_label = ctk.CTkLabel(self.alert_frame, text="", font=theme.FONT_BODY,
                                        text_color=theme.RED, wraplength=900, justify="left")
        self.alert_label.pack(padx=theme.PAD, pady=12)

        kpi = ctk.CTkFrame(scroll, fg_color="transparent")
        kpi.pack(fill="x", pady=(0, theme.PAD))
        kpi.grid_columnconfigure((0, 1, 2), weight=1)
        self.boxes = {}
        for i, (key, label, color) in enumerate(SERIES):
            box = StatBox(kpi, f"indice {label} (oggi)", color=color)
            box.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else theme.PAD, 0))
            self.boxes[key] = box

        # fattori del giorno
        self.factors_card = Card(scroll, title="Fattori di oggi")
        self.factors_card.pack(fill="x", pady=(0, theme.PAD))
        self.factors_frame = ctk.CTkFrame(self.factors_card, fg_color="transparent")
        self.factors_frame.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        # grafico con switch 7/30 giorni
        chart_card = Card(scroll, title="Andamento stime")
        chart_card.pack(fill="x", pady=(0, theme.PAD))
        switch_row = ctk.CTkFrame(chart_card, fg_color="transparent")
        switch_row.pack(fill="x", padx=theme.PAD)
        self.range_switch = ctk.CTkSegmentedButton(
            switch_row, values=["Settimana", "Mese"], command=self._on_range_change,
            selected_color=theme.ACCENT, selected_hover_color=theme.ACCENT_HOVER,
            font=theme.FONT_SMALL)
        self.range_switch.set("Settimana")
        self.range_switch.pack(anchor="w", pady=(0, 6))
        self.chart = EmbeddedChart(chart_card, height=290,
                                   interactive_builder=self._build_plotly,
                                   interactive_title="Stime ormonali")
        self.chart.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        # esami del sangue
        labs_card = Card(scroll, title="Valori reali da esami del sangue")
        labs_card.pack(fill="x", pady=(0, theme.PAD))
        labs_form = ctk.CTkFrame(labs_card, fg_color="transparent")
        labs_form.pack(fill="x", padx=theme.PAD, pady=(0, 8))
        self.lab_entries = {}
        for placeholder, key, width in (("Data (YYYY-MM-DD)", "date", 130),
                                        ("Testosterone ng/dL", "testosterone", 140),
                                        ("DHT ng/dL", "dht", 110),
                                        ("Cortisolo µg/dL", "cortisolo", 120)):
            entry = ctk.CTkEntry(labs_form, placeholder_text=placeholder,
                                 font=theme.FONT_BODY, width=width)
            entry.pack(side="left", padx=(0, 8))
            self.lab_entries[key] = entry
        self.lab_note = ctk.CTkEntry(labs_form, placeholder_text="note", font=theme.FONT_BODY)
        self.lab_note.pack(side="left", fill="x", expand=True, padx=(0, 8))
        primary_button(labs_form, "Salva esame", self._save_lab, width=110).pack(side="left")
        self.labs_list = ctk.CTkFrame(labs_card, fg_color="transparent")
        self.labs_list.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.refresh()

    def _on_range_change(self, value):
        self._range_days = 7 if value == "Settimana" else 30
        self._refresh_chart()

    def refresh(self):
        config = self.app.config_data
        if hormones_logic.chronic_deficit(config):
            self.alert_label.configure(text="⚠ " + hormones_logic.CHRONIC_DEFICIT_ALERT)
            self.alert_frame.pack(fill="x", pady=(0, theme.PAD), before=self.factors_card)
        else:
            self.alert_frame.pack_forget()

        est = hormones_logic.daily_estimate(repo.today(), config)
        for child in self.factors_frame.winfo_children():
            child.destroy()
        if est:
            for key, _, color in SERIES:
                self.boxes[key].set(f"{est[key]:.0f}", color)
            if est["factors"]:
                colors = {"buono": theme.GREEN, "neutro": theme.TEXT_DIM, "critico": theme.RED}
                for name, value, judgement in est["factors"]:
                    row = ctk.CTkFrame(self.factors_frame, fg_color="transparent")
                    row.pack(fill="x", pady=1)
                    ctk.CTkLabel(row, text="●", font=theme.FONT_SMALL,
                                 text_color=colors[judgement], width=20).pack(side="left")
                    ctk.CTkLabel(row, text=f"{name}: {value}", font=theme.FONT_BODY,
                                 text_color=theme.TEXT_DIM).pack(side="left")
            else:
                ctk.CTkLabel(self.factors_frame, text="Dati di oggi non ancora sufficienti.",
                             font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
        else:
            for key, _, _ in SERIES:
                self.boxes[key].set("—")
            ctk.CTkLabel(self.factors_frame,
                         text="Registra pasti, sonno, esercizio e umore per generare la stima.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")

        self._refresh_chart()
        self._refresh_labs()

    def _refresh_chart(self):
        data = hormones_logic.estimate_range(self._range_days, self.app.config_data)
        if len(data) >= 2:
            self.chart.render(lambda fig: self._draw_chart(fig, data))
        else:
            self.chart.show_empty("Servono almeno 2 giorni di dati")

    def _draw_chart(self, fig, data):
        ax = fig.add_subplot(111)
        style_axes(ax)
        dates = [d["date"][5:] for d in data]
        for key, label, color in SERIES:
            ax.plot(dates, [d[key] for d in data], color=color, marker="o",
                    markersize=3.5, linewidth=2, label=label)
        ax.set_ylim(0, 105)
        ax.axhline(50, color=theme.TEXT_FAINT, linewidth=0.8, linestyle="--", alpha=0.6)
        if len(dates) > 10:
            ax.tick_params(axis="x", rotation=45)
        ax.legend(facecolor=theme.BG_CARD, edgecolor=theme.BORDER,
                  labelcolor=theme.TEXT_DIM, fontsize=9)
        fig.tight_layout()

    def _build_plotly(self):
        import plotly.graph_objects as go
        data = hormones_logic.estimate_range(self._range_days, self.app.config_data)
        if len(data) < 2:
            return None
        dates = [d["date"] for d in data]
        fig = go.Figure()
        for key, label, color in SERIES:
            fig.add_scatter(x=dates, y=[d[key] for d in data], name=label,
                            mode="lines+markers", line={"color": color, "width": 3})
        fig.update_layout(yaxis={"range": [0, 105]})
        return plotly_layout(fig, f"Stime ormonali — ultimi {self._range_days} giorni")

    # ---------------------------------------------------------------- ESAMI

    def _save_lab(self):
        day = self.lab_entries["date"].get().strip() or repo.today()
        values = {}
        for key in ("testosterone", "dht", "cortisolo"):
            raw = self.lab_entries[key].get().strip().replace(",", ".")
            if raw:
                try:
                    values[key] = float(raw)
                except ValueError:
                    self.app.toast(f"Valore non valido per {key}.", "error")
                    return
            else:
                values[key] = None
        if all(v is None for v in values.values()):
            self.app.toast("Inserisci almeno un valore dell'esame.", "error")
            return
        repo.add_hormone_lab(day, values["testosterone"], values["dht"], values["cortisolo"],
                             self.lab_note.get().strip())
        for entry in self.lab_entries.values():
            entry.delete(0, "end")
        self.lab_note.delete(0, "end")
        self.app.toast("Esame salvato.", "success")
        self._refresh_labs()

    def _refresh_labs(self):
        for child in self.labs_list.winfo_children():
            child.destroy()
        labs = repo.get_hormone_labs()
        if not labs:
            ctk.CTkLabel(self.labs_list, text="Nessun esame registrato.",
                         font=theme.FONT_BODY, text_color=theme.TEXT_FAINT).pack(anchor="w")
            return
        for lab in labs[:20]:
            row = ctk.CTkFrame(self.labs_list, fg_color=theme.BG_HOVER, corner_radius=8)
            row.pack(fill="x", pady=2)
            parts = [lab["date"]]
            if lab["testosterone"] is not None:
                parts.append(f"T: {lab['testosterone']:g} ng/dL")
            if lab["dht"] is not None:
                parts.append(f"DHT: {lab['dht']:g} ng/dL")
            if lab["cortisolo"] is not None:
                parts.append(f"Cortisolo: {lab['cortisolo']:g} µg/dL")
            if lab["note"]:
                parts.append(lab["note"])
            ctk.CTkLabel(row, text="   ·   ".join(parts), font=theme.FONT_BODY,
                         text_color=theme.TEXT).pack(side="left", padx=10, pady=6)
            ghost_button(row, "✕", lambda i=lab["id"]: self._delete_lab(i),
                         width=26, height=22).pack(side="right", padx=6)

    def _delete_lab(self, lab_id):
        repo.delete_hormone_lab(lab_id)
        self._refresh_labs()
