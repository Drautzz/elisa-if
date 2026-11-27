"""Pacote principal da ATENA — nossa mentora de estudos para o ENEM inspirada no ELIZA.

Aqui expomos direto o motor `Eliza` e o `MatchResult` para facilitar os imports
no resto do projeto e nos testes.
"""

from src.eliza import Eliza, MatchResult

__all__ = ["Eliza", "MatchResult"]
