"""Ponto de entrada da aplicação CLI ATENA — Mentora de Estudos para o ENEM.

Execute no terminal com:
    python main.py
"""

from __future__ import annotations

import sys

from src.eliza import Eliza, run_chat


def _configure_utf8_io() -> None:
    """Configura entrada e saída padrão para UTF-8 quando suportado.

    Evita problemas de acentuação em terminais Windows (PowerShell/CMD).
    """
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def main() -> int:
    """Inicializa a interface de terminal e executa o loop da ATENA."""
    _configure_utf8_io()
    bot = Eliza()
    run_chat(eliza=bot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
