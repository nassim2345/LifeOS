"""Sezione Impostazioni: modifica di tutti i parametri di config.json."""
import customtkinter as ctk

from logic.config_manager import CONFIG_PATH, load_config, save_config
from ui import theme
from ui.widgets import Card, FormRow, primary_button, section_title


class SettingsSection(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        section_title(self, "Impostazioni", f"File di configurazione: {CONFIG_PATH}")

        card = Card(self)
        card.pack(fill="x", padx=theme.PAD_LG, pady=(0, theme.PAD))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=theme.PAD, pady=theme.PAD)

        self._entries = {}
        fields = [
            ("nome_utente", "Nome utente", str),
            ("api_key", "Chiave API Gemini", str),
            ("eta", "Età", int),
            ("occupazione", "Occupazione", str),
            ("budget_mensile", "Budget mensile (€)", float),
            ("obiettivo_calorico", "Obiettivo calorico (kcal)", int),
            ("obiettivo_proteine", "Obiettivo proteine (g)", int),
            ("peso_kg", "Peso (kg)", float),
            ("altezza_cm", "Altezza (cm)", float),
        ]
        self._field_types = {key: typ for key, _, typ in fields}

        for key, label, _ in fields:
            show = "•" if key == "api_key" else None
            row = FormRow(inner, label,
                          lambda parent, s=show: ctk.CTkEntry(parent, font=theme.FONT_BODY, show=s),
                          label_width=200)
            row.pack(fill="x", pady=6)
            self._entries[key] = row.widget

        btn_row = ctk.CTkFrame(inner, fg_color="transparent")
        btn_row.pack(fill="x", pady=(theme.PAD, 0))
        primary_button(btn_row, "Salva impostazioni", self._save).pack(side="left")
        self._show_key = False
        toggle = ctk.CTkButton(btn_row, text="Mostra chiave", fg_color="transparent",
                               hover_color=theme.BG_HOVER, border_width=1, border_color=theme.BORDER,
                               text_color=theme.TEXT_DIM, font=theme.FONT_BODY, height=36,
                               corner_radius=8, command=self._toggle_key)
        toggle.pack(side="left", padx=(10, 0))
        self._toggle_btn = toggle

        self.refresh()

    def refresh(self):
        config = load_config()
        for key, entry in self._entries.items():
            entry.delete(0, "end")
            entry.insert(0, str(config.get(key, "")))

    def _toggle_key(self):
        self._show_key = not self._show_key
        self._entries["api_key"].configure(show="" if self._show_key else "•")
        self._toggle_btn.configure(text="Nascondi chiave" if self._show_key else "Mostra chiave")

    def _save(self):
        config = load_config()
        for key, entry in self._entries.items():
            raw = entry.get().strip()
            typ = self._field_types[key]
            if typ in (int, float):
                try:
                    config[key] = typ(raw.replace(",", ".")) if raw else 0
                except ValueError:
                    self.app.toast(f"Valore non valido per '{key}': {raw}", "error")
                    return
            else:
                config[key] = raw
        save_config(config)
        self.app.reload_config()
        self.app.toast("Impostazioni salvate.", "success")
