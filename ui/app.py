"""Finestra principale: sidebar di navigazione e router tra sezioni."""
import importlib

import customtkinter as ctk

from ui import theme
from ui.widgets import Toast

# (chiave, etichetta sidebar, icona testuale, modulo, classe)
SECTIONS = [
    ("dashboard", "Dashboard", "◧", "ui.sections.dashboard", "DashboardSection"),
    ("nutrition", "Nutrizione", "◍", "ui.sections.nutrition", "NutritionSection"),
    ("routine", "Routine", "✓", "ui.sections.routine", "RoutineSection"),
    ("sleep", "Sonno", "☾", "ui.sections.sleep", "SleepSection"),
    ("mood", "Umore", "◐", "ui.sections.mood", "MoodSection"),
    ("hormones", "Ormoni", "⚗", "ui.sections.hormones", "HormonesSection"),
    ("journal", "Journal", "✎", "ui.sections.journal", "JournalSection"),
    ("finance", "Finanze", "€", "ui.sections.finance", "FinanceSection"),
    ("coach", "AI Coach", "▲", "ui.sections.coach", "CoachSection"),
    ("news", "AGI & AI News", "◈", "ui.sections.news", "NewsSection"),
    ("settings", "Impostazioni", "⚙", "ui.sections.settings", "SettingsSection"),
]


class PlaceholderSection(ctk.CTkFrame):
    def __init__(self, master, name, error=None):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(self, text=name, font=theme.FONT_TITLE, text_color=theme.TEXT).pack(pady=(80, 8))
        msg = "Sezione in costruzione." if not error else f"Errore caricamento sezione:\n{error}"
        ctk.CTkLabel(self, text=msg, font=theme.FONT_BODY, text_color=theme.TEXT_DIM).pack()


class App(ctk.CTk):
    def __init__(self, config, first_run_message=None):
        super().__init__(fg_color=theme.BG)
        self.config_data = config
        self.title("LifeOS")
        self.geometry("1280x800")
        self.minsize(1100, 700)

        self._frames = {}
        self._nav_buttons = {}
        self._current_key = None

        self._build_sidebar()

        self.content = ctk.CTkFrame(self, fg_color=theme.BG_PANEL, corner_radius=0)
        self.content.pack(side="left", fill="both", expand=True)

        self.show_section("dashboard")

        if first_run_message:
            self.after(600, lambda: Toast.show(self, first_run_message, "info", 12000))

    # ------------------------------------------------------------- sidebar

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        ctk.CTkLabel(sidebar, text="LifeOS", font=(theme.FONT_FAMILY, 22, "bold"),
                     text_color=theme.TEXT).pack(anchor="w", padx=20, pady=(24, 20))

        for key, label, icon, _, _ in SECTIONS:
            btn = ctk.CTkButton(
                sidebar, text=f"  {icon}   {label}", anchor="w",
                font=theme.FONT_SIDEBAR, height=40, corner_radius=8,
                fg_color="transparent", hover_color=theme.BG_HOVER,
                text_color=theme.TEXT_DIM,
                command=lambda k=key: self.show_section(k),
            )
            pady = (16, 2) if key == "settings" else 2
            btn.pack(fill="x", padx=10, pady=pady)
            self._nav_buttons[key] = btn

    # -------------------------------------------------------------- router

    def show_section(self, key):
        if self._current_key == key:
            frame = self._frames.get(key)
            if frame and hasattr(frame, "refresh"):
                frame.refresh()
            return
        if self._current_key:
            self._frames[self._current_key].pack_forget()
            self._nav_buttons[self._current_key].configure(
                fg_color="transparent", text_color=theme.TEXT_DIM)

        if key not in self._frames:
            self._frames[key] = self._create_section(key)
        frame = self._frames[key]
        frame.pack(fill="both", expand=True)
        if hasattr(frame, "refresh"):
            frame.refresh()

        self._nav_buttons[key].configure(fg_color=theme.BG_CARD, text_color=theme.TEXT)
        self._current_key = key

    def _create_section(self, key):
        entry = next(s for s in SECTIONS if s[0] == key)
        _, label, _, module_name, class_name = entry
        try:
            module = importlib.import_module(module_name)
            cls = getattr(module, class_name)
            return cls(self.content, self)
        except (ImportError, AttributeError) as e:
            return PlaceholderSection(self.content, label, error=str(e))

    # ---------------------------------------------------------------- util

    def toast(self, message, kind="info"):
        Toast.show(self, message, kind)

    def reload_config(self):
        from logic.config_manager import load_config
        self.config_data = load_config()

    def invalidate_section(self, key):
        """Forza la ricostruzione di una sezione al prossimo accesso."""
        frame = self._frames.pop(key, None)
        if frame:
            frame.destroy()
