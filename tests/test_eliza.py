"""Testes automatizados da ATENA — Mentora de Estudos para o ENEM.

Aqui a gente garante que cada pedacinho do projeto funciona direito antes de
entregar ou mexer em qualquer regra:
- limpeza de texto mantendo os acentos do português;
- inversão de pronomes e verbos em passada única (sem um atropelar o outro);
- precedência de prioridades entre as regras do ENEM;
- memória da conversa, fallbacks, entradas vazias e o loop de terminal.
"""

from __future__ import annotations

import random
import unicodedata
import unittest

from src.eliza import Eliza, run_chat
from src.rules import EMPTY_INPUT_RESPONSES, FALLBACK_RESPONSES, FAREWELL_RESPONSES, RULES
from src.text_processor import normalize_text, reflect, strip_accents, tokenize


class TestTextProcessor(unittest.TestCase):
    """Confere se a limpeza de strings e a reflexão de pronomes estão redondinhas."""

    def test_normalize_preserves_portuguese_accents_and_cleans_punctuation(self) -> None:
        # Testa uma frase cheia de espaços extras, maiúsculas, pontuação e acentos.
        raw = "  Olá!! Redação do ENEM: revisão espaçada, matemática e ciências...  "
        expected = "olá redação do enem revisão espaçada matemática e ciências"
        self.assertEqual(normalize_text(raw), expected)

    def test_normalize_handles_decomposed_unicode_nfd(self) -> None:
        # Garante que acentos separados (NFD, comuns no macOS) virem NFC bonitinho.
        decomposed = unicodedata.normalize("NFD", "Redação, intervenção e revisão!")
        result = normalize_text(decomposed)
        self.assertEqual(result, "redação intervenção e revisão")
        self.assertEqual(result, unicodedata.normalize("NFC", result))

    def test_normalize_preserves_intra_word_hyphen_and_removes_stray_hyphens(self) -> None:
        # Hífens dentro de palavras ("sinto-me", "texto-base") ficam; os soltos somem.
        self.assertEqual(
            normalize_text("Sinto-me -- sem foco no texto-base - hoje!"),
            "sinto-me sem foco no texto-base hoje",
        )

    def test_normalize_empty_and_punctuation_only(self) -> None:
        # Entradas vazias ou só com sinais não podem quebrar nada.
        self.assertEqual(normalize_text(""), "")
        self.assertEqual(normalize_text("   \t\n  "), "")
        self.assertEqual(normalize_text("...!!!???"), "")

    def test_strip_accents(self) -> None:
        self.assertEqual(strip_accents("Redação e revisão até logo!"), "Redacao e revisao ate logo!")

    def test_tokenize(self) -> None:
        self.assertEqual(
            tokenize("Eu reviso o texto-base, hoje!"),
            ["eu", "reviso", "o", "texto-base", "hoje"],
        )
        self.assertEqual(tokenize("   "), [])

    def test_reflect_bidirectional_pronouns_and_verbs(self) -> None:
        # Confere os pares principais nos dois sentidos (1ª <-> 2ª/3ª pessoa).
        cases = {
            "eu": "você",
            "você": "eu",
            "meu": "seu",
            "minha": "sua",
            "seu": "meu",
            "sua": "minha",
            "me": "te",
            "te": "me",
            "estou": "está",
            "está": "estou",
            "sou": "é",
            "é": "sou",
            "fui": "foi",
            "foi": "fui",
            "consigo": "consegue",
            "consegue": "consigo",
            "estudo": "estuda",
            "estuda": "estudo",
            "comigo": "com você",
            "com você": "comigo",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(reflect(source), expected)

    def test_reflect_single_pass_prevents_chained_overwrites(self) -> None:
        # Teste chave: se a troca não fosse em passada única, "eu" viraria "você"
        # e depois voltaria para "eu" na mesma frase.
        sentence = "eu sou seu aluno e você é meu"
        self.assertEqual(reflect(sentence), "você é meu aluno e eu sou seu")

        sentence_2 = "você me ajuda e eu te ouço"
        self.assertEqual(reflect(sentence_2), "eu te ajudo e você me ouve")

        sentence_3 = "minha redação está melhor que a sua e eu estudei muito"
        self.assertEqual(
            reflect(sentence_3),
            "sua redação estou melhor que a minha e você estudou muito",
        )

    def test_reflect_preserves_non_mapped_accented_words(self) -> None:
        # Palavras fora do dicionário (como "conclusão" e "redação") continuam intactas.
        self.assertEqual(
            reflect("eu não consigo fazer a conclusão da minha redação"),
            "você não consegue fazer a conclusão da sua redação",
        )


class TestEnemRulesAndPriority(unittest.TestCase):
    """Valida a base de regras do ENEM e se a prioridade está respeitando a ordem certa."""

    def test_minimum_rule_count_and_response_variety(self) -> None:
        # Confere o requisito mínimo de 25 regras e múltiplas variações por regra.
        self.assertGreaterEqual(len(RULES), 25)
        for rule in RULES:
            with self.subTest(rule=rule.name):
                self.assertGreaterEqual(
                    len(rule.responses),
                    3,
                    f"Regra '{rule.name}' deve ter múltiplas variações de resposta.",
                )

    def test_rules_are_sorted_by_descending_priority(self) -> None:
        # Garante que o motor realmente ordena da maior prioridade para a menor.
        bot = Eliza(rng=random.Random(42))
        priorities = [rule.priority for rule in bot.rules]
        self.assertEqual(priorities, sorted(priorities, reverse=True))

    def test_enem_domains_and_priority_precedence(self) -> None:
        bot = Eliza(rng=random.Random(42))

        # Cada frase abaixo mistura várias palavras-chave de propósito, para testar
        # se a regra mais específica/prioritária é a que ganha.
        precedence_cases = [
            # Bloqueios diretos com captura vencem menções amplas
            ("Eu não consigo fazer a conclusão da minha redação", "nao_consigo"),
            ("Eu não entendo a fórmula de estequiometria", "nao_entendo"),
            ("Preciso de ajuda com analise combinatoria", "preciso_de_ajuda"),
            ("Eu tenho dificuldade em matemática básica", "tenho_dificuldade"),
            # Redação (assuntos específicos vencem "redação" genérico e "eu estou")
            ("Estou em dúvida sobre a proposta de intervenção na minha redação", "redacao_intervencao"),
            ("Quero melhorar meu repertório sociocultural na redação", "redacao_repertorio"),
            ("Como funciona a nota das 5 competências da redação?", "redacao_competencias"),
            ("Como montar a tese e os argumentos da introdução?", "redacao_tese_tema"),
            ("Li os textos motivadores por 5 minutos", "duracao_tempo_estudo"),
            ("Eu sempre faço rascunho antes de passar a limpo", "rascunho_e_textos_motivadores"),
            ("Preciso treinar mais redação dissertativa toda semana", "redacao_geral"),
            # Rotina e estratégia de prova
            ("Como a TRI calcula minha nota no ENEM?", "tri_sistema_nota"),
            ("Quero usar revisão espaçada e caderno de erros", "revisao_espacada"),
            ("Fico sem tempo no dia da prova para passar o gabarito", "gestao_tempo_prova"),
            ("Estou fazendo simulados e provas antigas todo sábado", "simulados_provas_antigas"),
            ("Preciso montar um cronograma de estudos realista", "cronograma_rotina"),
            # As 4 grandes áreas do ENEM (e subtemas específicos de Matemática)
            ("analise combinatoria", "matematica_combinatoria"),
            ("Estou errando muito em geometria plana", "matematica_topico"),
            ("Estou errando muito em Matemática básica", "matematica"),
            ("Física e Química em Ciências da Natureza estão pesadas", "ciencias_natureza"),
            ("História e Geografia de Ciências Humanas são extensas", "ciencias_humanas"),
            ("Interpretação de texto em Linguagens me cansa", "linguagens"),
            # Dificuldades, cansaço, foco, base fraca e metas
            ("nao vai bem", "base_fraca_desempenho"),
            ("Estou procrastinando muito no celular hoje", "procrastinacao"),
            ("Estou com muita ansiedade pré-prova e medo de dar branco", "ansiedade_pre_prova"),
            ("Estou muito cansado e exausto dessa rotina", "cansaco_estudos"),
            ("Perco o foco e a concentração muito rápido", "falta_foco"),
            ("Estou desanimado com tanta matéria acumulada", "desmotivacao_atraso"),
            ("Quero passar em Medicina pelo SiSU", "objetivo_sisu_curso"),
        ]

        for message, expected_rule in precedence_cases:
            with self.subTest(message=message):
                result = bot.analyze(message)
                self.assertEqual(result.rule_name, expected_rule)
                self.assertFalse(result.used_fallback)

    def test_greeting_only_matches_standalone_greeting(self) -> None:
        # "Olá!" sozinho dá saudação; "Olá, quero melhorar meu cronograma" já vai direto ao tema.
        bot = Eliza(rng=random.Random(42))
        self.assertEqual(bot.analyze("Olá!").rule_name, "saudacao")
        self.assertEqual(bot.analyze("Bom dia, Atena!").rule_name, "saudacao")
        self.assertEqual(
            bot.analyze("Olá, quero melhorar meu cronograma de estudos").rule_name,
            "cronograma_rotina",
        )


class TestElizaEnemEngineAndChatFlow(unittest.TestCase):
    """Testa o fluxo real de resposta, memória, anti-repetição e o loop de chat."""

    def test_capture_group_and_pronoun_reflection_on_redacao_blocker(self) -> None:
        # Confere se "minha redação" vira "sua redação" dentro da resposta montada.
        bot = Eliza(rng=random.Random(7))
        result = bot.analyze("eu não consigo fazer a conclusão da minha redação")
        self.assertEqual(result.rule_name, "nao_consigo")
        self.assertEqual(
            result.captured_groups,
            ("fazer a conclusão da minha redação",),
        )
        self.assertEqual(
            result.reflected_groups,
            ("fazer a conclusão da sua redação",),
        )
        self.assertIn("fazer a conclusão da sua redação", result.response)

    def test_capture_group_and_pronoun_reflection_on_eu_sinto(self) -> None:
        bot = Eliza(rng=random.Random(11))
        result = bot.analyze("Eu sinto que você não me entende")
        self.assertEqual(result.rule_name, "eu_sinto")
        self.assertEqual(result.reflected_groups, ("que eu não te entendo",))
        self.assertIn("que eu não te entendo", result.response)

    def test_avoids_immediate_repetition_for_same_rule(self) -> None:
        # Chamando a mesma pergunta 10 vezes seguidas, nunca pode sair a mesma frase em sequência.
        bot = Eliza(rng=random.Random(123))
        previous = bot.respond("Como funciona a TRI?")
        for _ in range(10):
            current = bot.respond("Como funciona a TRI?")
            self.assertNotEqual(current, previous)
            previous = current

    def test_empty_and_punctuation_input_handled_gracefully(self) -> None:
        bot = Eliza(rng=random.Random(10))
        for raw in ("", "   ", "?!..."):
            with self.subTest(raw=raw):
                result = bot.analyze(raw)
                self.assertIn(result.response, EMPTY_INPUT_RESPONSES)
                self.assertTrue(result.used_fallback)

    def test_fallback_when_no_rule_and_no_memory(self) -> None:
        # Frase aleatória sem palavra-chave e com memória vazia cai no fallback do ENEM.
        bot = Eliza(rng=random.Random(10))
        result = bot.analyze("nuvem azul flutuando na janela")
        self.assertTrue(result.used_fallback)
        self.assertFalse(result.used_memory)
        self.assertIn(result.response, FALLBACK_RESPONSES)

    def test_memory_recall_on_unmatched_followup(self) -> None:
        # Primeiro falamos de TRI (que ativa memória), depois mandamos algo neutro
        # para ver a ATENA puxando o assunto da TRI de volta.
        bot = Eliza(rng=random.Random(10))
        first = bot.analyze("Como a TRI funciona nas questões fáceis?")
        self.assertEqual(first.rule_name, "tri_sistema_nota")
        self.assertGreaterEqual(len(bot.memory), 1)

        followup = bot.analyze("xyz frase neutra sem palavras chave")
        self.assertTrue(followup.used_memory)
        self.assertEqual(followup.rule_name, "__memory__")
        self.assertIn("tri", followup.response.lower())

        # Esvaziou a memória? Na próxima frase neutra ela vai para o fallback padrão.
        after_memory = bot.analyze("outra frase neutra qualquer")
        self.assertFalse(after_memory.used_memory)
        self.assertIn(after_memory.response, FALLBACK_RESPONSES)

    def test_exit_commands_detection(self) -> None:
        # Comandos isolados encerram o chat; frases que só contêm a palavra no meio, não.
        bot = Eliza()
        for cmd in (
            "sair",
            "SAIR!",
            "tchau",
            "exit",
            "quit",
            "Até logo",
            "ate logo",
            "encerrar",
            "encerrar programa",
        ):
            with self.subTest(cmd=cmd):
                self.assertTrue(bot.is_exit_command(cmd))

        self.assertFalse(bot.is_exit_command("Não quero sair do meu cronograma"))
        self.assertFalse(bot.is_exit_command("Estou estudando redação"))

    def test_run_chat_handles_empty_conversation_and_exit(self) -> None:
        # Simula um papo curtinho injetando entradas prontas no lugar do teclado.
        inputs = iter(["", "Olá", "Quero melhorar na redação", "encerrar programa"])
        outputs: list[str] = []

        run_chat(
            eliza=Eliza(rng=random.Random(1)),
            input_fn=lambda _prompt: next(inputs),
            output_fn=outputs.append,
            use_color=False,
        )

        joined = "\n".join(outputs)
        self.assertIn("ATENA", joined)
        self.assertTrue(
            any(farewell in outputs[-1] for farewell in FAREWELL_RESPONSES)
        )

    def test_run_chat_handles_keyboard_interrupt_gracefully(self) -> None:
        # Simula Ctrl+C e confere se o programa se despede sem estourar exceção.
        outputs: list[str] = []

        def raise_ctrl_c(_prompt: str) -> str:
            raise KeyboardInterrupt

        run_chat(
            eliza=Eliza(rng=random.Random(2)),
            input_fn=raise_ctrl_c,
            output_fn=outputs.append,
            use_color=False,
        )

        self.assertTrue(
            any(farewell in outputs[-1] for farewell in FAREWELL_RESPONSES)
        )

    def test_run_chat_handles_eof_gracefully(self) -> None:
        # Simula fim de entrada (Ctrl+D / pipe fechado) e verifica saída limpa.
        outputs: list[str] = []

        def raise_eof(_prompt: str) -> str:
            raise EOFError

        run_chat(
            eliza=Eliza(rng=random.Random(3)),
            input_fn=raise_eof,
            output_fn=outputs.append,
            use_color=False,
        )

        self.assertTrue(
            any(farewell in outputs[-1] for farewell in FAREWELL_RESPONSES)
        )


if __name__ == "__main__":
    unittest.main()
