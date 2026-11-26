"""Processamento, normalização de texto e inversão de pronomes em português.

Este módulo implementa a etapa de pré-processamento e pós-processamento
linguístico do chatbot ELIZA:

1. **Normalização de texto (`normalize_text`)**:
   - Aplica normalização Unicode NFC para padronizar caracteres acentuados.
   - Converte o texto para minúsculas.
   - Remove pontuação preservando acentos do português (á, é, í, ó, ú, â, ê, ô,
     ã, õ, ç) e hífens internos em palavras compostas ou ênclises (ex.: "sinto-me").
   - Elimina espaços duplicados e espaços nas extremidades.

2. **Reflexão / Inversão de pronomes e verbos (`reflect`)**:
   - Transforma trechos capturados da perspectiva do usuário (1ª pessoa) para a
     perspectiva da resposta da ELIZA (2ª/3ª pessoa com "você") e vice-versa.
   - Utiliza **varredura em passada única** com regex compilada e fronteiras de
     palavra Unicode, garantindo que substituições encadeadas (como "eu" -> "você"
     e "você" -> "eu") nunca se sobrescrevam erroneamente.
"""

from __future__ import annotations

import re
import unicodedata

# Mapa bidirecional de reflexão de pronomes e conjugações verbais em português.
# Cada chave mapeia para o termo refletido correspondente na perspectiva do interlocutor.
REFLECTIONS: dict[str, str] = {
    # Pronomes pessoais e oblíquos
    "eu": "você",
    "você": "eu",
    "voce": "eu",
    "vc": "eu",
    "tu": "eu",
    "me": "te",
    "te": "me",
    "mim": "você",
    "ti": "mim",
    "comigo": "com você",
    "com você": "comigo",
    "com voce": "comigo",
    "contigo": "comigo",
    # Pronomes possessivos
    "meu": "seu",
    "seu": "meu",
    "minha": "sua",
    "sua": "minha",
    "meus": "seus",
    "seus": "meus",
    "minhas": "suas",
    "suas": "minhas",
    "teu": "meu",
    "tua": "minha",
    "teus": "meus",
    "tuas": "minhas",
    # Verbos de ligação e auxiliares (1ª pessoa <-> 3ª pessoa / "você")
    "sou": "é",
    "é": "sou",
    "estou": "está",
    "está": "estou",
    "tô": "tá",
    "tá": "tô",
    "fui": "foi",
    "foi": "fui",
    "estive": "esteve",
    "esteve": "estive",
    "tenho": "tem",
    "tem": "tenho",
    "tive": "teve",
    "teve": "tive",
    "vou": "vai",
    "vai": "vou",
    "posso": "pode",
    "pode": "posso",
    "devo": "deve",
    "deve": "devo",
    # Verbos comuns em contextos de conversa e terapia
    "sinto": "sente",
    "sente": "sinto",
    "senti": "sentiu",
    "sentiu": "senti",
    "quero": "quer",
    "quer": "quero",
    "quis": "quis",
    "consigo": "consegue",
    "consegue": "consigo",
    "preciso": "precisa",
    "precisa": "preciso",
    "acho": "acha",
    "acha": "acho",
    "penso": "pensa",
    "pensa": "penso",
    "pensei": "pensou",
    "pensou": "pensei",
    "acredito": "acredita",
    "acredita": "acredito",
    "sei": "sabe",
    "sabe": "sei",
    "gosto": "gosta",
    "gosta": "gosto",
    "amo": "ama",
    "ama": "amo",
    "odeio": "odeia",
    "odeia": "odeio",
    "fico": "fica",
    "fica": "fico",
    "fiquei": "ficou",
    "ficou": "fiquei",
    "faço": "faz",
    "faz": "faço",
    "vejo": "vê",
    "vê": "vejo",
    "sonhei": "sonhou",
    "sonhou": "sonhei",
    "tentei": "tentou",
    "tentou": "tentei",
    "perdi": "perdeu",
    "perdeu": "perdi",
    "lembro": "lembra",
    "lembra": "lembro",
    "esqueço": "esquece",
    "esquece": "esqueço",
    "espero": "espera",
    "espera": "espero",
    "duvido": "duvida",
    "duvida": "duvido",
    "temo": "teme",
    "teme": "temo",
    "desejo": "deseja",
    "deseja": "desejo",
    "moro": "mora",
    "mora": "moro",
    "trabalho": "trabalha",
    "trabalha": "trabalho",
    "trabalhei": "trabalhou",
    "trabalhou": "trabalhei",
    "estudo": "estuda",
    "estuda": "estudo",
    "estudei": "estudou",
    "estudou": "estudei",
    "aprendo": "aprende",
    "aprende": "aprendo",
    "reviso": "revisa",
    "revisa": "reviso",
    "escrevo": "escreve",
    "escreve": "escrevo",
    "leio": "lê",
    "lê": "leio",
    "erro": "erra",
    "erra": "erro",
    "errei": "errou",
    "errou": "errei",
    "acerto": "acerta",
    "acerta": "acerto",
    "acertei": "acertou",
    "acertou": "acertei",
    "treino": "treina",
    "treina": "treino",
    "procrastino": "procrastina",
    "procrastina": "procrastino",
    "entendo": "entende",
    "entende": "entendo",
    "ouço": "ouve",
    "ouve": "ouço",
    "ajudo": "ajuda",
    "ajuda": "ajudo",
    "fiz": "fez",
    "fez": "fiz",
}

# Expressão regular para limpeza de pontuação:
# Remove qualquer caractere que NÃO seja letra/dígito Unicode (\w), espaço (\s) ou hífen (-).
_NON_WORD_RE = re.compile(r"[^\w\s-]", flags=re.UNICODE)

# Remove hífens isolados ou nas bordas de palavras (mantém hífens internos, ex.: "sinto-me").
_STRAY_HYPHEN_RE = re.compile(r"(?<!\w)-|-(?!\w)", flags=re.UNICODE)

# Colapsa múltiplos espaços/quebras de linha em um único espaço.
_WHITESPACE_RE = re.compile(r"\s+", flags=re.UNICODE)


def _build_reflection_pattern(mapping: dict[str, str]) -> re.Pattern[str]:
    """Compila uma expressão regular única para substituição em passada única.

    As chaves são ordenadas da maior para a menor para garantir que expressões
    compostas (como "com você") tenham prioridade sobre palavras isoladas ("você").
    Os delimitadores ``(?<!\\w)`` e ``(?!\\w)`` funcionam corretamente com
    caracteres acentuados do português em Python 3.
    """
    sorted_keys = sorted(mapping.keys(), key=len, reverse=True)
    escaped = "|".join(re.escape(key) for key in sorted_keys)
    return re.compile(rf"(?<!\w)({escaped})(?!\w)", flags=re.IGNORECASE | re.UNICODE)


_REFLECTION_PATTERN = _build_reflection_pattern(REFLECTIONS)


def normalize_text(text: str) -> str:
    """Normaliza uma entrada de texto preservando a acentuação do português.

    Passos executados:
    1. Converte para forma canônica Unicode NFC (unifica acentos combinantes).
    2. Converte todos os caracteres para minúsculas.
    3. Substitui pontuação (ex.: ``!``, ``?``, ``.``, ``,``, ``;``, ``:``) por espaço,
       mantendo letras acentuadas e hífens intra-palavra (ex.: ``sinto-me``).
    4. Remove hífens soltos e colapsa espaços múltiplos em um único espaço.

    Args:
        text: Texto bruto digitado pelo usuário.

    Returns:
        Texto limpo, em minúsculas e pronto para correspondência de padrões.
    """
    if not text:
        return ""

    normalized = unicodedata.normalize("NFC", text).lower()
    normalized = _NON_WORD_RE.sub(" ", normalized)
    normalized = _STRAY_HYPHEN_RE.sub(" ", normalized)
    normalized = _WHITESPACE_RE.sub(" ", normalized).strip()
    return normalized


def strip_accents(text: str) -> str:
    """Remove diacríticos/acentos de uma string usando decomposição Unicode NFD.

    Útil para comparações tolerantes a digitação sem acento (ex.: comandos de saída
    como "até logo" vs. "ate logo"), sem afetar a exibição ao usuário.

    Args:
        text: Texto de entrada.

    Returns:
        Texto sem acentos.
    """
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )


def clean_fragment(fragment: str) -> str:
    """Limpa um trecho capturado por regex antes de inseri-lo na resposta.

    Remove espaços extras e pontuação residual nas extremidades sem alterar
    o conteúdo léxico principal nem remover acentos.

    Args:
        fragment: Trecho capturado por um grupo de expressão regular.

    Returns:
        Trecho limpo e padronizado.
    """
    if not fragment:
        return ""
    cleaned = _NON_WORD_RE.sub(" ", fragment)
    cleaned = _STRAY_HYPHEN_RE.sub(" ", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned


def tokenize(text: str) -> list[str]:
    """Divide um texto normalizado em tokens de palavras.

    Args:
        text: Texto a ser tokenizado.

    Returns:
        Lista de palavras extraídas do texto.
    """
    cleaned = normalize_text(text)
    return cleaned.split() if cleaned else []


def reflect(fragment: str) -> str:
    """Aplica inversão de pronomes e verbos em passada única.

    Converte declarações da 1ª pessoa para a 2ª/3ª pessoa (e vice-versa)
    de acordo com o dicionário ``REFLECTIONS``. Como ``re.sub`` percorre a
    string da esquerda para a direita sem reavaliar trechos já substituídos,
    inversões simétricas como ``"eu" <-> "você"`` ou ``"meu" <-> "seu"``
    jamais se sobrescrevem.

    Exemplo:
        >>> reflect("eu sou seu amigo e você é meu")
        'você é meu amigo e eu sou seu'

    Args:
        fragment: Trecho capturado da fala do usuário.

    Returns:
        Trecho com pronomes e verbos refletidos em português.
    """
    cleaned = clean_fragment(fragment)
    if not cleaned:
        return ""

    def _replace_match(match: re.Match[str]) -> str:
        token = match.group(0).lower()
        return REFLECTIONS.get(token, match.group(0))

    return _REFLECTION_PATTERN.sub(_replace_match, cleaned)
