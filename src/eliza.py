"""Motor de conversação e loop CLI do chatbot ELIZA.

Implementa o pipeline clássico de processamento de linguagem natural inspirado
no ELIZA de Joseph Weizenbaum (1966):

    Entrada do usuário
        -> Normalização (minúsculas, limpeza de pontuação, preservação de acentos)
        -> Busca por prioridade (regras ordenadas por peso decrescente)
        -> Captura de padrão (expressão regular com grupos de captura)
        -> Reflexão / Inversão de pronomes e verbos em passada única
        -> Montagem da resposta (com variação anti-repetição e memória de tópicos)

Também fornece o loop interativo de terminal (CLI) com tratamento gracioso de
entradas vazias, comandos de saída explícitos, ``KeyboardInterrupt`` (Ctrl+C) e
``EOFError``.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass
import random
import sys

from src.rules import (
    EMPTY_INPUT_RESPONSES,
    FALLBACK_RESPONSES,
    FAREWELL_RESPONSES,
    RULES,
    Rule,
)
from src.text_processor import normalize_text, reflect, strip_accents

# Comandos de saída reconhecidos (comparados sem acento e em minúsculas).
EXIT_COMMANDS: frozenset[str] = frozenset(
    {
        "sair",
        "tchau",
        "adeus",
        "ate logo",
        "ate mais",
        "encerrar",
        "fim",
        "exit",
        "quit",
        "bye",
    }
)

# Códigos ANSI para melhorar a legibilidade em terminais interativos (TTY).
_ANSI_RESET = "\033[0m"
_ANSI_BOLD = "\033[1m"
_ANSI_CYAN = "\033[36m"
_ANSI_GREEN = "\033[32m"
_ANSI_DIM = "\033[2m"


@dataclass(frozen=True)
class MatchResult:
    """Resultado detalhado do processamento de uma fala pela ELIZA.

    Útil tanto para o funcionamento interno quanto para depuração, testes
    automatizados e demonstração didática do algoritmo.
    """

    response: str
    rule_name: str | None
    priority: int | None
    normalized_input: str
    captured_groups: tuple[str, ...] = ()
    reflected_groups: tuple[str, ...] = ()
    used_memory: bool = False
    used_fallback: bool = False


class Eliza:
    """Motor de conversação da ELIZA ENEM — Mentora e Orientadora de Estudos."""

    def __init__(
        self,
        rules: Sequence[Rule] = RULES,
        rng: random.Random | None = None,
        memory_capacity: int = 10,
    ) -> None:
        """Inicializa o motor ELIZA.

        Args:
            rules: Conjunto de regras de correspondência. É automaticamente
                ordenado por ``priority`` decrescente para assegurar a
                precedência de palavras-chave mais relevantes.
            rng: Instância opcional de ``random.Random`` (útil para testes
                determinísticos).
            memory_capacity: Número máximo de tópicos guardados na memória
                conversacional para retomada futura.
        """
        # Ordenação estável por prioridade decrescente (estilo tabela SCRIPT).
        self.rules: tuple[Rule, ...] = tuple(
            sorted(rules, key=lambda rule: rule.priority, reverse=True)
        )
        self._rng: random.Random = rng if rng is not None else random.Random()
        self._memory: deque[str] = deque(maxlen=memory_capacity)
        self._last_choice: dict[str, str] = {}

    @property
    def memory(self) -> tuple[str, ...]:
        """Retorna uma cópia imutável dos tópicos atualmente memorizados."""
        return tuple(self._memory)

    def is_exit_command(self, user_input: str) -> bool:
        """Verifica se a entrada do usuário corresponde a um comando de saída."""
        normalized = strip_accents(normalize_text(user_input))
        return normalized in EXIT_COMMANDS

    def farewell(self) -> str:
        """Seleciona uma mensagem de despedida amigável."""
        return self._choose_non_repeating("__farewell__", FAREWELL_RESPONSES)

    def _choose_non_repeating(self, key: str, options: Sequence[str]) -> str:
        """Escolhe uma resposta aleatória evitando repetir a última usada.

        Args:
            key: Identificador do grupo de respostas (nome da regra ou categoria).
            options: Coleção não vazia de opções de texto.

        Returns:
            Texto escolhido.
        """
        if len(options) == 1:
            choice = options[0]
        else:
            last = self._last_choice.get(key)
            candidates = [opt for opt in options if opt != last] or list(options)
            choice = self._rng.choice(candidates)
        self._last_choice[key] = choice
        return choice

    def _safe_format(self, template: str, groups: tuple[str, ...]) -> str:
        """Preenche placeholders ``{0}``, ``{1}``... de forma segura."""
        try:
            return template.format(*groups)
        except (IndexError, KeyError):
            return template

    def _record_memory(self, rule: Rule, reflected_groups: tuple[str, ...]) -> None:
        """Armazena um prompt de retomada de tópico na memória da conversa."""
        if not rule.memorize or not rule.memory_templates:
            return
        template = self._rng.choice(rule.memory_templates)
        prompt = self._safe_format(template, reflected_groups)
        if prompt and prompt not in self._memory:
            self._memory.append(prompt)

    def analyze(self, user_input: str) -> MatchResult:
        """Processa a mensagem do usuário e retorna o resultado completo do pipeline.

        Etapas:
        1. Normalização da string (minúsculas, limpeza de pontuação, acentos preservados).
        2. Tratamento gracioso se a entrada estiver vazia ou contiver apenas pontuação.
        3. Busca sequencial nas regras ordenadas por prioridade decrescente.
        4. Captura dos grupos da regex e reflexão de pronomes/verbos em passada única.
        5. Registro opcional na memória de conversa e montagem da resposta.
        6. Caso nenhuma regra case, retoma um tópico memorizado ou usa *fallback* neutro.

        Args:
            user_input: Mensagem bruta enviada pelo usuário.

        Returns:
            ``MatchResult`` com a resposta gerada e metadados do casamento.
        """
        normalized = normalize_text(user_input)

        # Entrada vazia ou apenas pontuação/espaços.
        if not normalized:
            response = self._choose_non_repeating("__empty__", EMPTY_INPUT_RESPONSES)
            return MatchResult(
                response=response,
                rule_name=None,
                priority=None,
                normalized_input="",
                used_fallback=True,
            )

        # Busca por prioridade: a primeira regra que casar vence.
        for rule in self.rules:
            match = rule.pattern.search(normalized)
            if not match:
                continue

            captured = tuple(group for group in match.groups() if group is not None)
            reflected = tuple(reflect(group) for group in captured)

            template = self._choose_non_repeating(rule.name, rule.responses)
            response = self._safe_format(template, reflected)

            self._record_memory(rule, reflected)

            return MatchResult(
                response=response,
                rule_name=rule.name,
                priority=rule.priority,
                normalized_input=normalized,
                captured_groups=captured,
                reflected_groups=reflected,
            )

        # Nenhuma regra específica casou: tenta retomar um tópico memorizado.
        if self._memory:
            memory_prompt = self._memory.popleft()
            return MatchResult(
                response=memory_prompt,
                rule_name="__memory__",
                priority=None,
                normalized_input=normalized,
                used_memory=True,
                used_fallback=True,
            )

        # Último recurso: resposta neutra de continuidade (fallback rogeriano).
        fallback = self._choose_non_repeating("__fallback__", FALLBACK_RESPONSES)
        return MatchResult(
            response=fallback,
            rule_name="__fallback__",
            priority=None,
            normalized_input=normalized,
            used_fallback=True,
        )

    def respond(self, user_input: str) -> str:
        """Gera a resposta textual da ELIZA para a entrada fornecida."""
        return self.analyze(user_input).response


def _format_label(label: str, color: str, use_color: bool) -> str:
    """Aplica estilização ANSI ao rótulo do falante quando o terminal suporta."""
    if not use_color:
        return label
    return f"{_ANSI_BOLD}{color}{label}{_ANSI_RESET}"


def _format_banner(use_color: bool) -> str:
    """Constrói o cabeçalho de boas-vindas e instruções iniciais da CLI."""
    border = "=" * 70
    title = "  ELIZA ENEM — Mentora e Orientadora de Estudos (Estilo Weizenbaum)"
    subtitle = (
        "  Converse sobre Redação, áreas do ENEM, TRI, simulados, cronograma\n"
        "  ou bloqueios de estudo. Usa regex, prioridade e reflexão de pronomes."
    )
    instructions = (
        "  Comandos para encerrar: sair | tchau | exit | quit | Ctrl+C"
    )
    if use_color:
        return (
            f"{_ANSI_CYAN}{border}{_ANSI_RESET}\n"
            f"{_ANSI_BOLD}{_ANSI_CYAN}{title}{_ANSI_RESET}\n"
            f"{_ANSI_DIM}{subtitle}{_ANSI_RESET}\n"
            f"{_ANSI_DIM}{instructions}{_ANSI_RESET}\n"
            f"{_ANSI_CYAN}{border}{_ANSI_RESET}"
        )
    return f"{border}\n{title}\n{subtitle}\n{instructions}\n{border}"


def run_chat(
    eliza: Eliza | None = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    use_color: bool | None = None,
) -> None:
    """Executa o loop contínuo de conversa no terminal (CLI).

    Trata de forma graciosa:
    - Entradas vazias (convida o estudante a continuar sem encerrar o chat).
    - Comandos de saída explícitos (``sair``, ``tchau``, ``exit``, ``quit``, etc.).
    - ``KeyboardInterrupt`` (Ctrl+C) e ``EOFError`` (fim da entrada padrão).

    Args:
        eliza: Instância de ``Eliza`` (criada automaticamente se omitida).
        input_fn: Função de leitura de entrada (injetável para testes).
        output_fn: Função de escrita de saída (injetável para testes).
        use_color: Força uso ou desativação de cores ANSI; por padrão detecta
            automaticamente via ``sys.stdout.isatty()``.
    """
    bot = eliza if eliza is not None else Eliza()
    color_enabled = (
        bool(getattr(sys.stdout, "isatty", lambda: False)())
        if use_color is None
        else use_color
    )

    eliza_label = _format_label("ELIZA ENEM >", _ANSI_CYAN, color_enabled)
    user_label = _format_label("Estudante  >", _ANSI_GREEN, color_enabled)

    output_fn(_format_banner(color_enabled))
    output_fn(
        f"\n{eliza_label} Olá! Eu sou a ELIZA ENEM, sua mentora de estudos. "
        "Qual é o seu maior foco ou desafio na preparação para o ENEM hoje?\n"
    )

    while True:
        try:
            raw_input = input_fn(f"{user_label} ")
        except KeyboardInterrupt:
            output_fn(f"\n\n{eliza_label} {bot.farewell()}")
            break
        except EOFError:
            output_fn(f"\n{eliza_label} {bot.farewell()}")
            break

        if bot.is_exit_command(raw_input):
            output_fn(f"{eliza_label} {bot.farewell()}")
            break

        reply = bot.respond(raw_input)
        output_fn(f"{eliza_label} {reply}\n")
