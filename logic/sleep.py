"""Logica sonno: calcolo durata con attraversamento della mezzanotte."""


def sleep_duration_minutes(ora_addormentamento, ora_sveglia):
    """Durata in minuti tra addormentamento e sveglia (gestisce il passaggio di mezzanotte).

    Ritorna None se gli orari non sono validi (formato hh:mm).
    """
    def parse(value):
        parts = value.strip().split(":")
        if len(parts) != 2:
            return None
        try:
            h, m = int(parts[0]), int(parts[1])
        except ValueError:
            return None
        if not (0 <= h <= 23 and 0 <= m <= 59):
            return None
        return h * 60 + m

    start = parse(ora_addormentamento)
    end = parse(ora_sveglia)
    if start is None or end is None:
        return None
    minutes = end - start
    if minutes <= 0:
        minutes += 24 * 60
    return minutes


def format_duration(minutes):
    if minutes is None:
        return "—"
    h, m = divmod(int(minutes), 60)
    return f"{h}h {m:02d}m"
