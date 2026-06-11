"""LifeOS — entry point."""
import customtkinter as ctk

from database.db import init_db
from logic.config_manager import CONFIG_PATH, api_key_configured, ensure_config


def main():
    config, created = ensure_config()
    init_db()

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    first_run_message = None
    if created:
        first_run_message = (
            f"Benvenuto in LifeOS. Ho creato il file di configurazione in:\n{CONFIG_PATH}\n"
            "Inserisci la tua chiave API Gemini nel campo \"api_key\" (puoi farlo anche da Impostazioni)."
        )
    elif not api_key_configured(config):
        first_run_message = (
            "Chiave API Gemini non configurata: le funzioni AI non sono disponibili.\n"
            f"Inseriscila in Impostazioni oppure direttamente in:\n{CONFIG_PATH}"
        )

    from ui.app import App
    app = App(config, first_run_message=first_run_message)
    app.mainloop()


if __name__ == "__main__":
    main()
