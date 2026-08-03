"""Entry point. Delegates to the generic agent CLI.

    python main.py list
    python main.py run image_to_html files/hero.png -o Output/hero.html
"""

from Code.core.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
