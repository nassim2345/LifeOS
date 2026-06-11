"""Visualizzatore Plotly: eseguito come sottoprocesso per non bloccare l'app principale.

Uso: python plotly_viewer.py <percorso_html> [titolo]
"""
import sys


def main():
    if len(sys.argv) < 2:
        sys.exit(1)
    html_path = sys.argv[1]
    title = sys.argv[2] if len(sys.argv) > 2 else "LifeOS — Grafico"
    try:
        import webview
        webview.create_window(title, html_path, width=1000, height=640)
        webview.start()
    except Exception:  # noqa: BLE001 — fallback: browser di sistema
        import webbrowser
        webbrowser.open(f"file:///{html_path}")


if __name__ == "__main__":
    main()
