"""Layer grafici unificato.

- Embedded: matplotlib (FigureCanvasTkAgg) con stile scuro coerente e fade-in leggero.
- Interattivo: Plotly → HTML temporaneo → finestra pywebview in sottoprocesso
  (evita conflitti di event-loop con Tkinter); fallback: browser di sistema.
"""
import os
import subprocess
import sys
import tempfile

import customtkinter as ctk
import matplotlib
matplotlib.use("Agg")  # noqa: E402 — backend deciso prima di pyplot
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ui import theme
from ui.widgets import ghost_button

_VIEWER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plotly_viewer.py")

FADE_STEPS = 8
FADE_INTERVAL_MS = 28


def style_axes(ax):
    """Applica il tema scuro a un Axes matplotlib."""
    ax.set_facecolor(theme.BG_CARD)
    for spine in ax.spines.values():
        spine.set_color(theme.BORDER)
    ax.tick_params(colors=theme.TEXT_DIM, labelsize=9)
    ax.xaxis.label.set_color(theme.TEXT_DIM)
    ax.yaxis.label.set_color(theme.TEXT_DIM)
    ax.title.set_color(theme.TEXT)
    ax.grid(True, color=theme.BORDER, linewidth=0.5, alpha=0.5)
    ax.set_axisbelow(True)


def plotly_layout(fig, title=""):
    """Applica il tema scuro a una figura Plotly."""
    fig.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor=theme.BG,
        plot_bgcolor=theme.BG_PANEL,
        font={"family": theme.FONT_FAMILY, "color": theme.TEXT},
        margin={"l": 50, "r": 30, "t": 60, "b": 50},
    )
    return fig


def open_interactive(fig, title="Grafico"):
    """Apre una figura Plotly in una finestra pywebview separata (sottoprocesso)."""
    html_path = os.path.join(tempfile.gettempdir(), "lifeos_chart.html")
    fig.write_html(html_path, include_plotlyjs="cdn")
    try:
        subprocess.Popen([sys.executable, _VIEWER, html_path, title],
                         creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError:
        import webbrowser
        webbrowser.open(f"file:///{html_path}")


class EmbeddedChart(ctk.CTkFrame):
    """Grafico matplotlib embedded, con pulsante opzionale 'Apri interattivo'.

    Uso:
        chart = EmbeddedChart(parent, height=300, interactive_builder=lambda: plotly_fig)
        chart.render(draw_fn)   # draw_fn(fig) disegna sulla Figure
    """

    def __init__(self, master, height=300, interactive_builder=None, interactive_title="Grafico", **kwargs):
        kwargs.setdefault("fg_color", theme.BG_CARD)
        kwargs.setdefault("corner_radius", theme.RADIUS)
        super().__init__(master, **kwargs)
        self._height = height
        self._fade_job = None

        self.figure = Figure(figsize=(7, height / 100), dpi=100, facecolor=theme.BG_CARD)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=theme.BG_CARD, highlightthickness=0, height=height)
        widget.pack(fill="both", expand=True, padx=8, pady=(8, 0))

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x")
        if interactive_builder:
            ghost_button(bottom, "Apri interattivo ⤢",
                         lambda: self._open_interactive(interactive_builder, interactive_title),
                         height=28, width=140).pack(side="right", padx=8, pady=6)
        else:
            ctk.CTkFrame(bottom, fg_color="transparent", height=6).pack()

    def _open_interactive(self, builder, title):
        try:
            fig = builder()
            if fig is not None:
                open_interactive(fig, title)
        except Exception as e:  # noqa: BLE001 — il grafico interattivo non deve mai crashare l'app
            from ui.widgets import Toast
            Toast.show(self.winfo_toplevel(), f"Impossibile aprire il grafico interattivo: {e}", "error")

    def render(self, draw_fn):
        """Pulisce la figura, chiama draw_fn(figure) e mostra con fade-in."""
        if self._fade_job:
            try:
                self.after_cancel(self._fade_job)
            except ValueError:
                pass
            self._fade_job = None
        self.figure.clear()
        draw_fn(self.figure)
        self._artists = []
        for ax in self.figure.get_axes():
            self._artists.extend(ax.lines)
            self._artists.extend(ax.patches)
            self._artists.extend(ax.collections)
        self._fade_step(0)

    def _fade_step(self, step):
        alpha = (step + 1) / FADE_STEPS
        for artist in self._artists:
            try:
                base = getattr(artist, "_lifeos_base_alpha", None)
                if base is None:
                    base = artist.get_alpha() if artist.get_alpha() is not None else 1.0
                    artist._lifeos_base_alpha = base
                artist.set_alpha(base * alpha)
            except (AttributeError, TypeError):
                pass
        self.canvas.draw_idle()
        if step + 1 < FADE_STEPS:
            self._fade_job = self.after(FADE_INTERVAL_MS, lambda: self._fade_step(step + 1))
        else:
            self._fade_job = None

    def show_empty(self, message="Nessun dato ancora"):
        self.figure.clear()
        self.figure.text(0.5, 0.5, message, ha="center", va="center",
                         color=theme.TEXT_FAINT, fontsize=12, family=theme.FONT_FAMILY)
        self.canvas.draw_idle()
