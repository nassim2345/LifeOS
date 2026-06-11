"""Componenti UI riusabili."""
import threading
import tkinter as tk

import customtkinter as ctk

from ui import theme


def run_async(widget, work_fn, on_success, on_error):
    """Esegue work_fn in un thread; richiama i callback nel main thread Tk.

    Da usare per ogni chiamata Gemini: la UI non si blocca mai.
    """
    def worker():
        try:
            result = work_fn()
        except Exception as e:  # noqa: BLE001 — l'errore viene consegnato al callback
            widget.after(0, lambda: on_error(e))
            return
        widget.after(0, lambda: on_success(result))

    threading.Thread(target=worker, daemon=True).start()


class Card(ctk.CTkFrame):
    """Pannello scuro arrotondato con titolo opzionale."""

    def __init__(self, master, title=None, **kwargs):
        kwargs.setdefault("fg_color", theme.BG_CARD)
        kwargs.setdefault("corner_radius", theme.RADIUS)
        super().__init__(master, **kwargs)
        if title:
            ctk.CTkLabel(self, text=title, font=theme.FONT_SUBTITLE,
                         text_color=theme.TEXT).pack(anchor="w", padx=theme.PAD, pady=(theme.PAD, 4))


class StatBox(ctk.CTkFrame):
    """Numero grande con etichetta, per KPI."""

    def __init__(self, master, label, value="—", color=theme.TEXT, **kwargs):
        kwargs.setdefault("fg_color", theme.BG_CARD)
        kwargs.setdefault("corner_radius", theme.RADIUS)
        super().__init__(master, **kwargs)
        self.value_label = ctk.CTkLabel(self, text=value, font=theme.FONT_BIG_NUMBER, text_color=color)
        self.value_label.pack(padx=theme.PAD_LG, pady=(theme.PAD, 0))
        ctk.CTkLabel(self, text=label, font=theme.FONT_SMALL,
                     text_color=theme.TEXT_DIM).pack(padx=theme.PAD_LG, pady=(0, theme.PAD))

    def set(self, value, color=None):
        self.value_label.configure(text=value)
        if color:
            self.value_label.configure(text_color=color)


class ProgressRow(ctk.CTkFrame):
    """Etichetta + barra di progresso + valore testuale."""

    def __init__(self, master, label, **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text=label, font=theme.FONT_BODY, text_color=theme.TEXT_DIM).pack(side="left")
        self.value_label = ctk.CTkLabel(top, text="", font=theme.FONT_BODY, text_color=theme.TEXT)
        self.value_label.pack(side="right")
        self.bar = ctk.CTkProgressBar(self, height=10, corner_radius=5,
                                      fg_color=theme.BG_HOVER, progress_color=theme.ACCENT)
        self.bar.pack(fill="x", pady=(6, 0))
        self.bar.set(0)

    def update_progress(self, fraction, text, color=theme.ACCENT):
        self.bar.set(max(0.0, min(1.0, fraction)))
        self.bar.configure(progress_color=color)
        self.value_label.configure(text=text)


class FormRow(ctk.CTkFrame):
    """Etichetta a sinistra + widget di input a destra."""

    def __init__(self, master, label, widget_factory, label_width=160, **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        ctk.CTkLabel(self, text=label, font=theme.FONT_BODY, text_color=theme.TEXT_DIM,
                     width=label_width, anchor="w").pack(side="left")
        self.widget = widget_factory(self)
        self.widget.pack(side="left", fill="x", expand=True)


class Toast:
    """Notifica temporanea in basso nella finestra (errori e conferme)."""

    @staticmethod
    def show(root, message, kind="info", duration_ms=4000):
        colors = {"info": theme.ACCENT, "success": theme.GREEN, "error": theme.RED}
        frame = ctk.CTkFrame(root, fg_color=theme.BG_CARD, corner_radius=theme.RADIUS,
                             border_width=1, border_color=colors.get(kind, theme.ACCENT))
        label = ctk.CTkLabel(frame, text=message, font=theme.FONT_BODY,
                             text_color=theme.TEXT, wraplength=520, justify="left")
        label.pack(padx=theme.PAD, pady=10)
        frame.place(relx=0.5, rely=0.97, anchor="s")
        root.after(duration_ms, frame.destroy)


class Slider1to10(ctk.CTkFrame):
    """Slider 1-10 con valore visibile."""

    def __init__(self, master, initial=5, **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        self.var = tk.IntVar(value=initial)
        self.slider = ctk.CTkSlider(self, from_=1, to=10, number_of_steps=9,
                                    command=self._on_change, progress_color=theme.ACCENT)
        self.slider.set(initial)
        self.slider.pack(side="left", fill="x", expand=True)
        self.value_label = ctk.CTkLabel(self, text=str(initial), width=28,
                                        font=theme.FONT_BODY, text_color=theme.TEXT)
        self.value_label.pack(side="left", padx=(8, 0))

    def _on_change(self, value):
        self.var.set(round(value))
        self.value_label.configure(text=str(round(value)))

    def get(self):
        return self.var.get()

    def set(self, value):
        self.slider.set(value)
        self._on_change(value)


def section_title(master, text, subtitle=None):
    """Titolo standard di sezione."""
    frame = ctk.CTkFrame(master, fg_color="transparent")
    frame.pack(fill="x", padx=theme.PAD_LG, pady=(theme.PAD_LG, theme.PAD))
    ctk.CTkLabel(frame, text=text, font=theme.FONT_TITLE, text_color=theme.TEXT).pack(anchor="w")
    if subtitle:
        ctk.CTkLabel(frame, text=subtitle, font=theme.FONT_BODY,
                     text_color=theme.TEXT_DIM).pack(anchor="w", pady=(2, 0))
    return frame


def primary_button(master, text, command, **kwargs):
    kwargs.setdefault("fg_color", theme.ACCENT)
    kwargs.setdefault("hover_color", theme.ACCENT_HOVER)
    kwargs.setdefault("font", theme.FONT_BODY)
    kwargs.setdefault("corner_radius", 8)
    kwargs.setdefault("height", 36)
    return ctk.CTkButton(master, text=text, command=command, **kwargs)


def ghost_button(master, text, command, **kwargs):
    kwargs.setdefault("fg_color", "transparent")
    kwargs.setdefault("hover_color", theme.BG_HOVER)
    kwargs.setdefault("border_width", 1)
    kwargs.setdefault("border_color", theme.BORDER)
    kwargs.setdefault("text_color", theme.TEXT_DIM)
    kwargs.setdefault("font", theme.FONT_BODY)
    kwargs.setdefault("corner_radius", 8)
    kwargs.setdefault("height", 36)
    return ctk.CTkButton(master, text=text, command=command, **kwargs)
