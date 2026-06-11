"""Logica routine: timer meditazione con suono di fine."""
import threading

MEDITATION_SECONDS = 10 * 60


def play_end_sound():
    """Suono di fine meditazione (non bloccante)."""
    def _beep():
        try:
            import winsound
            for freq in (523, 659, 784):  # arpeggio Do-Mi-Sol, discreto
                winsound.Beep(freq, 280)
        except (ImportError, RuntimeError):
            print("\a", end="", flush=True)

    threading.Thread(target=_beep, daemon=True).start()


class MeditationTimer:
    """Countdown gestito con tk.after dal widget chiamante.

    Il widget chiama tick() ogni secondo; il timer mantiene lo stato.
    """

    def __init__(self, seconds=MEDITATION_SECONDS):
        self.total = seconds
        self.remaining = seconds
        self.running = False

    def start(self):
        self.running = True

    def pause(self):
        self.running = False

    def reset(self):
        self.running = False
        self.remaining = self.total

    def tick(self):
        """Decrementa di 1s. Ritorna True se il timer è appena terminato."""
        if not self.running or self.remaining <= 0:
            return False
        self.remaining -= 1
        if self.remaining <= 0:
            self.running = False
            play_end_sound()
            return True
        return False

    @property
    def display(self):
        m, s = divmod(self.remaining, 60)
        return f"{m:02d}:{s:02d}"
