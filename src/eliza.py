"""Motor de conversação e interface de terminal da ATENA.

Aqui é onde toda a mágica do estilo ELIZA (Joseph Weizenbaum, 1966) acontece
na prática. O fluxo de cada mensagem recebida segue sempre esta sequência:

    Mensagem do estudante
        -> Normalização (minúsculas, limpeza de pontuação, acentos preservados)
        -> Busca nas regras por ordem de prioridade (das mais importantes para as genéricas)
        -> Captura do trecho relevante via regex
        -> Inversão de pronomes e verbos em passada única
        -> Escolha de uma resposta sem repetir a última + registro na memória da conversa

Também deixamos aqui o loop interativo do terminal (`run_chat`), já preparado
para lidar de boa com Enter vazio, comandos de saída, Ctrl+C e fim de entrada.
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

# Palavras/expressões que encerram a conversa (checamos tudo sem acento e em minúsculas).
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

# Códigos ANSI simples para dar uma corzinha no terminal quando ele suportar.
_ANSI_RESET = "\033[0m"
_ANSI_BOLD = "\033[1m"
_ANSI_CYAN = "\033[36m"
_ANSI_GREEN = "\033[32m"
_ANSI_DIM = "\033[2m"


@dataclass(frozen=True)
class MatchResult:
    """Guarda não só a resposta final, mas também os bastidores de como ela foi gerada.

    Isso facilita muito na hora de testar e também para mostrar na apresentação
    qual regra venceu, qual grupo foi capturado e como ficou após a reflexão.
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
    """Motor principal da ATENA — Mentora de Estudos para o ENEM."""

    def __init__(
        self,
        rules: Sequence[Rule] = RULES,
        rng: random.Random | None = None,
        memory_capacity: int = 10,
    ) -> None:
        """Prepara o motor com as regras ordenadas e a memória da sessão.

        Aceitar um `rng` opcional é um truque ótimo para testes: no uso real fica
        aleatório de verdade, e nos testes podemos fixar uma seed para resultados previsíveis.
        """
        # Já ordena da maior prioridade para a menor uma vez só na inicialização.
        self.rules: tuple[Rule, ...] = tuple(
            sorted(rules, key=lambda rule: rule.priority, reverse=True)
        )
        self._rng: random.Random = rng if rng is not None else random.Random()
        # Fila limitada (deque) para guardar assuntos importantes citados antes.
        self._memory: deque[str] = deque(maxlen=memory_capacity)
        # Lembra a última resposta usada em cada regra para não ficar repetitivo.
        self._last_choice: dict[str, str] = {}

    @property
    def memory(self) -> tuple[str, ...]:
        """Devolve uma cópia imutável dos tópicos guardados na memória atual."""
        return tuple(self._memory)

    def is_exit_command(self, user_input: str) -> bool:
        """Checa se o estudante digitou algum comando para encerrar o chat."""
        normalized = strip_accents(normalize_text(user_input))
        return normalized in EXIT_COMMANDS

    def farewell(self) -> str:
        """Escolhe uma mensagem de despedida sem repetir a anterior."""
        return self._choose_non_repeating("__farewell__", FAREWELL_RESPONSES)

    def _choose_non_repeating(self, key: str, options: Sequence[str]) -> str:
        """Sorteia uma opção da lista evitando repetir duas vezes seguidas a mesma frase."""
        if len(options) == 1:
            choice = options[0]
        else:
            last = self._last_choice.get(key)
            candidates = [opt for opt in options if opt != last] or list(options)
            choice = self._rng.choice(candidates)
        self._last_choice[key] = choice
        return choice

    def _safe_format(self, template: str, groups: tuple[str, ...]) -> str:
        """Encaixa os trechos capturados ({0}, {1}...) no template sem risco de quebrar."""
        try:
            return template.format(*groups)
        except (IndexError, KeyError):
            # Se por algum motivo faltar grupo para preencher, devolve o texto cru mesmo.
            return template

    def _record_memory(self, rule: Rule, reflected_groups: tuple[str, ...]) -> None:
        """Salva uma pergunta de gancho na memória se a regra for relevante."""
        if not rule.memorize or not rule.memory_templates:
            return
        template = self._rng.choice(rule.memory_templates)
        prompt = self._safe_format(template, reflected_groups)
        # Evita empilhar a mesma lembrança repetida na memória.
        if prompt and prompt not in self._memory:
            self._memory.append(prompt)

    def analyze(self, user_input: str) -> MatchResult:
        """Executa o pipeline completo sobre a fala do estudante e devolve o MatchResult."""
        normalized = normalize_text(user_input)

        # Se a pessoa só apertou Enter ou mandou pontuação solta ("???"), responde com calma.
        if not normalized:
            response = self._choose_non_repeating("__empty__", EMPTY_INPUT_RESPONSES)
            return MatchResult(
                response=response,
                rule_name=None,
                priority=None,
                normalized_input="",
                used_fallback=True,
            )

        # Percorre as regras já ordenadas por prioridade: a primeira que casar leva.
        for rule in self.rules:
            match = rule.pattern.search(normalized)
            if not match:
                continue

            # Pega os grupos capturados pela regex e aplica a inversão de pronomes/verbos.
            captured = tuple(group for group in match.groups() if group is not None)
            reflected = tuple(reflect(group) for group in captured)

            # Monta a resposta escolhendo uma variação diferente da última usada.
            template = self._choose_non_repeating(rule.name, rule.responses)
            response = self._safe_format(template, reflected)

            # Se essa regra tiver memória ativada, guarda o gancho para puxar assunto depois.
            self._record_memory(rule, reflected)

            return MatchResult(
                response=response,
                rule_name=rule.name,
                priority=rule.priority,
                normalized_input=normalized,
                captured_groups=captured,
                reflected_groups=reflected,
            )

        # Se nada casou, mas a gente guardou algum assunto importante antes, puxa ele de volta!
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

        # Se nem a memória tinha algo pendente, recorre a uma pergunta neutra de fallback.
        fallback = self._choose_non_repeating("__fallback__", FALLBACK_RESPONSES)
        return MatchResult(
            response=fallback,
            rule_name="__fallback__",
            priority=None,
            normalized_input=normalized,
            used_fallback=True,
        )

    def respond(self, user_input: str) -> str:
        """Atalho direto quando só queremos o texto final da resposta."""
        return self.analyze(user_input).response


def _format_label(label: str, color: str, use_color: bool) -> str:
    """Colore o nome de quem está falando quando o terminal suporta ANSI."""
    if not use_color:
        return label
    return f"{_ANSI_BOLD}{color}{label}{_ANSI_RESET}"


def _format_banner(use_color: bool) -> str:
    """Monta o cabeçalho de abertura com as instruções rápidas para o estudante."""
    border = "=" * 70
    title = "  ATENA — Mentora de Estudos para o ENEM (Inspirada no ELIZA)"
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
    """Mantém o loop de conversa rodando no terminal até o usuário decidir sair.

    Os parâmetros `input_fn` e `output_fn` ficam injetáveis justamente para
    conseguirmos testar o loop inteiro automaticamente sem travar esperando teclado.
    """
    bot = eliza if eliza is not None else Eliza()
    # Só ativa cores se estiver num terminal interativo de verdade (evita lixo em pipes).
    color_enabled = (
        bool(getattr(sys.stdout, "isatty", lambda: False)())
        if use_color is None
        else use_color
    )

    eliza_label = _format_label("ATENA     >", _ANSI_CYAN, color_enabled)
    user_label = _format_label("Estudante >", _ANSI_GREEN, color_enabled)

    output_fn(_format_banner(color_enabled))
    output_fn(
        f"\n{eliza_label} Olá! Eu sou a ATENA, sua mentora de estudos para o ENEM. "
        "Qual é o seu maior foco ou desafio na preparação hoje?\n"
    )

    while True:
        try:
            raw_input = input_fn(f"{user_label} ")
        except KeyboardInterrupt:
            # Se o usuário der Ctrl+C, despede com educação em vez de jogar traceback na tela.
            output_fn(f"\n\n{eliza_label} {bot.farewell()}")
            break
        except EOFError:
            # Mesma coisa se a entrada terminar (Ctrl+D ou simulação via pipe).
            output_fn(f"\n{eliza_label} {bot.farewell()}")
            break

        # Checa se o estudante quer encerrar a sessão.
        if bot.is_exit_command(raw_input):
            output_fn(f"{eliza_label} {bot.farewell()}")
            break

        # Processa a fala e imprime a resposta da ATENA.
        reply = bot.respond(raw_input)
        output_fn(f"{eliza_label} {reply}\n")
