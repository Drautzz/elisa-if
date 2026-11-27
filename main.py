"""Arquivo principal para rodar a ATENA no terminal.

É só executar `python main.py` que a conversa já começa.
"""

from __future__ import annotations

import sys

from src.eliza import Eliza, run_chat


def _configure_utf8_io() -> None:
    """Força UTF-8 no terminal para os acentos não quebrarem no Windows.

    Quem já rodou Python no PowerShell ou no CMD sabe que às vezes o 'ç' e o
    'ã' viram símbolos estranhos. Aqui a gente tenta reconfigurar entrada,
    saída e erro padrão para UTF-8; se o ambiente não suportar, seguimos sem quebrar.
    """
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                # Em alguns ambientes redirecionados o reconfigure não rola — tudo certo.
                pass


def main() -> int:
    """Prepara o terminal, cria a instância da ATENA e inicia o bate-papo."""
    _configure_utf8_io()
    bot = Eliza()
    run_chat(eliza=bot)
    return 0


# Garante que o chat só abra quando este arquivo for rodado diretamente
# (e não quando alguém importar algo dele nos testes, por exemplo).
if __name__ == "__main__":
    raise SystemExit(main())
