"""Funções de limpeza de texto e inversão de pronomes/verbos em português.

Antes de tentar casar qualquer regra com a fala do estudante, a gente precisa
dar uma boa "arrumada" na frase: passar para minúsculas, tirar pontuações
sobrando e deixar os acentos do português intactos.

E depois que uma regra captura um trecho do que a pessoa disse, entra a parte
mais legal do estilo ELIZA: refletir pronomes e verbos ("eu" <-> "você",
"minha" <-> "sua", "consigo" <-> "consegue") em uma passada só, para que a
ATENA devolva a pergunta de um jeito natural e sem sobrescrever nada por engano.
"""

from __future__ import annotations

import re
import unicodedata

# Tabela de trocas entre quem fala (estudante) e quem responde (ATENA).
# A ideia é espelhar a frase nos dois sentidos: se o usuário fala de si ("eu", "minha"),
# vira "você", "sua"; se ele fala da mentora ("você", "seu"), vira "eu", "meu".
REFLECTIONS: dict[str, str] = {
    # Pronomes pessoais e oblíquos (incluindo "vc" e "voce" sem acento, bem comum em chat)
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
    # Verbos de ligação e auxiliares (1ª pessoa <-> "você")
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
    # Verbos do dia a dia e da rotina de estudos para o ENEM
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

# Pega tudo o que NÃO é letra/número (incluindo acentos, graças ao \w Unicode),
# espaço ou hífen — é isso que vamos limpar da frase.
_NON_WORD_RE = re.compile(r"[^\w\s-]", flags=re.UNICODE)

# Limpa hífens soltos (" - " ou "--"), mas mantém hífens dentro de palavras
# compostas ou pronomes ligados ao verbo, tipo "texto-base" e "sinto-me".
_STRAY_HYPHEN_RE = re.compile(r"(?<!\w)-|-(?!\w)", flags=re.UNICODE)

# Junta vários espaços, tabs ou quebras de linha em um espacinho só.
_WHITESPACE_RE = re.compile(r"\s+", flags=re.UNICODE)


def _build_reflection_pattern(mapping: dict[str, str]) -> re.Pattern[str]:
    """Monta uma única regex com todas as palavras da tabela de reflexão.

    A gente ordena da chave maior para a menor para que expressões compostas
    como "com você" sejam reconhecidas antes da palavra isolada "você".
    Usar (?<!\\w) e (?!\\w) garante fronteira exata de palavra mesmo com acento.
    """
    sorted_keys = sorted(mapping.keys(), key=len, reverse=True)
    escaped = "|".join(re.escape(key) for key in sorted_keys)
    return re.compile(rf"(?<!\w)({escaped})(?!\w)", flags=re.IGNORECASE | re.UNICODE)


# Já deixamos a regex compilada na carga do módulo para ficar bem rápida durante o chat.
_REFLECTION_PATTERN = _build_reflection_pattern(REFLECTIONS)


def normalize_text(text: str) -> str:
    """Deixa a frase do usuário limpinha para o reconhecimento de padrões.

    O que acontece aqui:
    - Padroniza acentos com Unicode NFC (evita diferenças invisíveis de teclado).
    - Joga tudo para minúsculas.
    - Tira pontuação sobrando (! ? . , ; :), mantendo acentos e hífens internos.
    - Remove espaços extras no começo, meio e fim.
    """
    if not text:
        return ""

    normalized = unicodedata.normalize("NFC", text).lower()
    normalized = _NON_WORD_RE.sub(" ", normalized)
    normalized = _STRAY_HYPHEN_RE.sub(" ", normalized)
    normalized = _WHITESPACE_RE.sub(" ", normalized).strip()
    return normalized


def strip_accents(text: str) -> str:
    """Remove os acentos de uma string (útil para checar comandos como 'ate logo').

    A técnica é clássica no Python: decompõe a letra e o acento com NFD e
    descarta só as marcas combinantes (categoria 'Mn').
    """
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )


def clean_fragment(fragment: str) -> str:
    """Dá uma limpeza rápida no trecho capturado antes de encaixá-lo na resposta.

    Assim a gente evita devolver pontuação sobrando ou espaços duplos no meio
    da frase montada pela ATENA.
    """
    if not fragment:
        return ""
    cleaned = _NON_WORD_RE.sub(" ", fragment)
    cleaned = _STRAY_HYPHEN_RE.sub(" ", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned


def tokenize(text: str) -> list[str]:
    """Separa o texto já normalizado em uma lista de palavras."""
    cleaned = normalize_text(text)
    return cleaned.split() if cleaned else []


def reflect(fragment: str) -> str:
    """Inverte pronomes e verbos em uma única passada pela string.

    Por que em passada única?
    Se a gente fizesse vários `.replace()` um atrás do outro, trocar "eu" por
    "você" e logo depois trocar "você" por "eu" acabaria desfazendo a primeira
    troca! Com `re.sub` usando uma função de callback, cada trecho é visitado
    uma única vez da esquerda para a direita — zero sobrescrita.

    Exemplo:
        >>> reflect("eu sou seu aluno e você é meu")
        'você é meu aluno e eu sou seu'
    """
    cleaned = clean_fragment(fragment)
    if not cleaned:
        return ""

    def _replace_match(match: re.Match[str]) -> str:
        token = match.group(0).lower()
        return REFLECTIONS.get(token, match.group(0))

    return _REFLECTION_PATTERN.sub(_replace_match, cleaned)
