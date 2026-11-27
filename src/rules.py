"""Base de regras e respostas da ATENA — Mentora de Estudos para o ENEM.

Aqui fica o "cérebro" conversacional do projeto, inspirado no script original
do ELIZA (Joseph Weizenbaum, 1966), mas todo voltado para quem está se
preparando para o ENEM.

Como as prioridades funcionam na prática:
- Quanto maior o número em `priority`, mais cedo a regra é testada.
- Bloqueios diretos com captura de frase ("não consigo...", "não entendo...",
  "tenho dificuldade em...") e temas bem específicos do ENEM (Proposta de
  Intervenção, Repertório, TRI, Redação, Revisão Espaçada, etc.) vêm antes de
  padrões mais soltos como "eu estou" ou "sim"/"não".
- Quando uma regra tem `memorize=True`, a ATENA guarda um gancho sobre aquele
  assunto para retomar depois caso o estudante mande alguma frase sem padrão claro.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Rule:
    """Molde imutável de uma regra de conversa da ATENA.

    Cada regra junta: um nome fácil de identificar, o peso de prioridade,
    palavras-chave de referência, a regex compilada, as variações de resposta
    (com {0}, {1}... quando há captura) e, se fizer sentido, frases para memória.
    """

    name: str
    priority: int
    keywords: tuple[str, ...]
    pattern: re.Pattern[str]
    responses: tuple[str, ...]
    memorize: bool = False
    memory_templates: tuple[str, ...] = ()


def _compile(pattern: str) -> re.Pattern[str]:
    """Atalho para compilar todas as regex já aceitando acentos e ignorando maiúsculas."""
    return re.compile(pattern, flags=re.IGNORECASE | re.UNICODE)


# Nossas 47 regras voltadas para a rotina do ENEM.
# Mesmo organizadas por blocos aqui embaixo, o motor ordena tudo por `priority`
# na hora que a ATENA é inicializada.
RULES: tuple[Rule, ...] = (
    # ------------------------------------------------------------------
    # BLOCO 1: Saudação isolada e bloqueios diretos com reflexão (91 - 98)
    # ------------------------------------------------------------------
    # Obs.: a saudação usa ^ e $ de propósito — assim "oi!" ativa saudação,
    # mas "oi, estou travado na redação" pula direto para a regra de redação.
    Rule(
        name="saudacao",
        priority=98,
        keywords=("olá", "oi", "bom dia", "boa tarde", "boa noite"),
        pattern=_compile(
            r"^(?:ol[aá]|oi+|e\s+a[ií]|bom\s+dia|boa\s+tarde|boa\s+noite|"
            r"salve|hey|hello|tudo\s+bem)(?:\s+(?:atena|eliza|elisa))?$"
        ),
        responses=(
            "Olá! Que bom ver você por aqui. Qual é a sua meta ou maior dúvida nos estudos para o ENEM hoje?",
            "Oi! Pronta para te ajudar a destravar sua preparação para o ENEM. Vamos focar em redação, alguma área do conhecimento ou no seu cronograma?",
            "Olá! Como está o ritmo dos seus estudos para o ENEM nesta semana?",
            "Bem-vindo à nossa sessão de mentoria! Sobre qual parte da sua preparação para o ENEM você quer conversar agora?",
        ),
    ),
    Rule(
        name="nao_consigo",
        priority=95,
        keywords=("não consigo", "não posso", "não sei como"),
        pattern=_compile(
            r"(?:\beu\s+)?n[aã]o\s+(?:consigo|posso|sei\s+como)\s+(.+)"
        ),
        responses=(
            "Por que você acha que não consegue {0}?",
            "Em qual etapa exatamente você trava quando tenta {0}?",
            "Que pequeno passo prático você poderia testar hoje para começar a {0}?",
            "Você já tentou dividir a tarefa de {0} em blocos menores e mais simples?",
        ),
        memorize=True,
        memory_templates=(
            "Há pouco você comentou que não consegue {0}. Já pensou em uma estratégia específica para destravar isso nesta semana?",
        ),
    ),
    Rule(
        name="nao_entendo",
        priority=93,
        keywords=("não entendo", "não compreendo"),
        pattern=_compile(
            r"(?:\beu\s+)?n[aã]o\s+(?:entendo|compreendo)\s+(.+)"
        ),
        responses=(
            "O que exatamente em {0} parece mais confuso para você agora?",
            "Quando você estuda {0}, prefere começar pela teoria básica ou por questões resolvidas?",
            "Qual conceito anterior você acha que pode estar faltando para dominar {0}?",
            "Se você tivesse que explicar o básico de {0} para um amigo, em que ponto pararia?",
        ),
        memorize=True,
        memory_templates=(
            "Antes você disse que não entende {0}. Vale a pena reservar um bloco de revisão ativa para esse tema?",
        ),
    ),
    # Pedido direto de ajuda: captura o tema exato que o aluno citou para responder em cima dele.
    Rule(
        name="preciso_de_ajuda",
        priority=92,
        keywords=("preciso de ajuda", "me ajuda", "ajuda com", "ajuda em"),
        pattern=_compile(
            r"(?:\beu\s+)?(?:preciso\s+de\s+ajuda|me\s+ajud[ae]|quero\s+ajuda|ajuda)\s+"
            r"(?:com|em|para|na|no|nas|nos)\s+(.+)"
        ),
        responses=(
            "Vamos focar em {0}! Nesse assunto, você sente mais dificuldade na teoria básica ou na hora de resolver questões do ENEM?",
            "Ótimo, podemos trabalhar juntos em {0}. Qual parte específica de {0} costuma te travar mais?",
            "Para destravar {0}, vale começar por questões fáceis de provas antigas e mapear onde o erro aparece. Como você tem estudado {0} até agora?",
            "Entendi, vamos olhar para {0} com calma. Você sente que falta revisão da base ou mais prática de exercícios nisso?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre {0} que você mencionou: já pensou em separar uma pequena lista de questões do ENEM só sobre isso nesta semana?",
        ),
    ),
    Rule(
        name="tenho_dificuldade",
        priority=91,
        keywords=("tenho dificuldade", "dificuldade em", "dificuldade com"),
        pattern=_compile(
            r"(?:\beu\s+)?(?:tenho\s+)?(?:muita\s+)?dificuldade\s+"
            r"(?:em|com|para|na|no|nas|nos)\s+(.+)"
        ),
        responses=(
            "Essa dificuldade em {0} aparece mais na teoria ou na hora de resolver questões do ENEM?",
            "Há quanto tempo você percebe essa trava com {0}, e como tem treinado esse assunto?",
            "Se você listasse os 3 erros mais comuns que comete em {0}, quais seriam?",
            "Como você poderia encaixar 30 minutos semanais focados só em fortalecer a base de {0}?",
        ),
        memorize=True,
        memory_templates=(
            "Voltando à sua dificuldade em {0}: qual será o próximo exercício prático que você fará sobre isso?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 2: Tudo sobre Redação do ENEM (86 - 90)
    # Os subtemas (intervenção, repertório, competências, tese) têm peso
    # maior que "redação" genérico para dar respostas bem mais certeiras.
    # ------------------------------------------------------------------
    Rule(
        name="redacao_intervencao",
        priority=90,
        keywords=("proposta de intervenção", "intervenção", "conclusão", "5 elementos"),
        pattern=_compile(
            r"\b(?:proposta\s+de\s+interven[cç][aã]o|interven[cç][aã]o|"
            r"conclus[aã]o|cinco\s+elementos|5\s+elementos|detalhamento|agente)\b"
        ),
        responses=(
            "Na Competência 5, a proposta de intervenção precisa dos 5 elementos: agente, ação, meio/modo, efeito e detalhamento. Qual deles você costuma esquecer na conclusão?",
            "A sua proposta de intervenção costuma responder diretamente aos problemas apresentados nos parágrafos de desenvolvimento?",
            "Que tal checar sua última conclusão: o agente é específico (como um Ministério) e o meio/modo está bem claro com 'por meio de'?",
            "Você costuma planejar a proposta de intervenção já no projeto de texto antes de escrever ou deixa para pensar só no final?",
        ),
        memorize=True,
        memory_templates=(
            "Antes falamos sobre a proposta de intervenção na redação. Você já tem um checklist fixo dos 5 elementos para usar nos treinos?",
        ),
    ),
    Rule(
        name="redacao_repertorio",
        priority=90,
        keywords=("repertório", "sociocultural", "citação", "alusão", "filósofo"),
        pattern=_compile(
            r"\b(?:repert[oó]rio|sociocultural|cita[cç][aã]o|cita[cç][oõ]es|"
            r"alus[aã]o|alus[oõ]es|fil[oó]sofos?|soci[oó]logos?|repert[oó]rio\s+coringa)\b"
        ),
        responses=(
            "Um bom repertório sociocultural no ENEM precisa ser legitimado, pertinente ao tema e produtivo no argumento. Como você costuma conectar suas citações à sua tese?",
            "Em vez de decorar dezenas de frases soltas, já pensou em organizar um banco de 2 repertórios por eixo temático (educação, saúde, meio ambiente, tecnologia)?",
            "Qual eixo temático te deixa mais inseguro na hora de escolher um repertório sociocultural?",
            "Você tem usado dados, livros, filmes ou referências históricas nos seus treinos de redação?",
        ),
        memorize=True,
        memory_templates=(
            "Você mencionou repertório sociocultural antes. Já escolheu um eixo temático para montar seu caderno de referências nesta semana?",
        ),
    ),
    Rule(
        name="redacao_competencias",
        priority=89,
        keywords=("competência", "competências", "nota 1000", "norma culta", "coesão"),
        pattern=_compile(
            r"\b(?:compet[eê]ncias?|nota\s+1000|nota\s+mil|norma\s+culta|"
            r"coes[aã]o|coer[eê]ncia|conectivos?|grade\s+de\s+corre[cç][aã]o)\b"
        ),
        responses=(
            "Analisando as 5 competências da redação do ENEM (C1 norma culta, C2 tema/repertório, C3 projeto de texto, C4 coesão, C5 intervenção), em qual delas você tem perdido mais pontos?",
            "Para evoluir na Competência 4, usar conectivos interparágrafos e intraparágrafos faz muita diferença. Você já revisa seus conectivos antes de passar a limpo?",
            "Você costuma corrigir suas redações olhando os critérios de cada competência separadamente?",
            "Se pudesse subir 40 pontos em uma única competência neste mês, qual escolheria atacar primeiro?",
        ),
    ),
    Rule(
        name="redacao_tese_tema",
        priority=88,
        keywords=("tese", "tema", "introdução", "desenvolvimento", "argumentação", "projeto de texto"),
        pattern=_compile(
            r"\b(?:tese|tema|temas|fuga\s+ao\s+tema|tangenciamento|"
            r"introdu[cç][aã]o|desenvolvimento|argumenta[cç][aã]o|argumentos?|"
            r"projeto\s+de\s+texto|par[aá]grafos?|problematiza[cç][aã]o)\b"
        ),
        responses=(
            "Um projeto de texto forte começa identificando as palavras-chave do tema e definindo dois argumentos claros já na tese. Você faz rascunho de esquema antes de escrever?",
            "Nos parágrafos de desenvolvimento, você costuma seguir a estrutura tópico frasal + repertório + aprofundamento crítico?",
            "O que mais te desafia ao receber um tema novo: definir a tese ou evitar tangenciar o recorte temático?",
            "Quanto tempo você reserva para ler os textos motivadores e planejar a tese antes de começar a redigir?",
        ),
    ),
    # Captura respostas com duração de tempo (ex.: "5 minutos", "1 hora", "meia hora"),
    # muito comuns quando a ATENA pergunta quanto tempo o aluno leva nos textos motivadores,
    # no rascunho ou nos estudos diários.
    Rule(
        name="duracao_tempo_estudo",
        priority=88,
        keywords=("minutos", "horas", "meia hora", "uma hora"),
        pattern=_compile(
            r"\b(?:\d+\s*(?:min(?:utos?)?|h(?:oras?)?|h\d+)|meia\s+hora|uma\s+hora)\b"
        ),
        responses=(
            "Esse tempo é um ótimo ponto de referência! O mais importante é observar se ele te permite concluir a etapa com calma e sem comprometer o restante da prova. Você sente que esse ritmo tem funcionado bem?",
            "Legal ter essa noção de tempo! Nos treinos cronometrados, você consegue manter esse mesmo ritmo sem se apressar no final?",
            "Conhecer quanto tempo você leva ajuda muito na estratégia do ENEM. Depois dessa etapa, costuma sobrar tempo tranquilo para revisar ou passar a limpo?",
        ),
    ),
    # Trata respostas diretas sobre textos motivadores e rascunho sem repetir a mesma pergunta.
    Rule(
        name="rascunho_e_textos_motivadores",
        priority=87,
        keywords=("textos motivadores", "rascunho", "passar a limpo", "folha definitiva"),
        pattern=_compile(
            r"\b(?:textos?\s+motivadores?|rascunho|passar\s+a\s+limpo|folha\s+definitiva)\b"
        ),
        responses=(
            "Usar bem os textos motivadores (sem copiar trechos) e fazer um rascunho ou esquema rápido evita muita perda de tempo e ajuda a manter o foco no tema. Como você costuma organizar suas ideias nessa etapa?",
            "Fazer um esquema antes do rascunho e reservar alguns minutos para revisar antes de passar a limpo faz bastante diferença na nota final. Em qual parte do texto você sente que demora mais?",
            "Ótimo! Ao ler os textos motivadores, vale grifar as palavras-chave do recorte temático para garantir que a tese não tangencie. Você costuma fazer essas marcações na prova?",
        ),
    ),
    Rule(
        name="redacao_geral",
        priority=86,
        keywords=("redação", "dissertativo", "argumentativo", "escrever redação"),
        pattern=_compile(
            r"\b(?:reda[cç][aã]o|reda[cç][oõ]es|dissertativo|argumentativo|"
            r"texto\s+dissertativo)\b"
        ),
        responses=(
            "A redação tem um peso enorme na média do ENEM! Com que frequência você tem escrito e corrigido redações por semana?",
            "Na estrutura dissertativo-argumentativa, qual parte exige mais esforço seu hoje: introdução, desenvolvimento ou conclusão?",
            "Quanto tempo você tem levado do rascunho até a versão final da sua redação?",
            "Qual foi o último tema de redação que você treinou e qual feedback recebeu dele?",
        ),
        memorize=True,
        memory_templates=(
            "Mais cedo falamos sobre a redação do ENEM. Qual será o próximo tema que você vai treinar nesta semana?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 3: Estratégia de prova e rotina de estudos (84 - 89)
    # TRI, revisão espaçada, tempo de prova, simulados e cronograma.
    # ------------------------------------------------------------------
    Rule(
        name="tri_sistema_nota",
        priority=89,
        keywords=("tri", "teoria de resposta ao item", "coerência pedagógica", "chute", "chutar"),
        pattern=_compile(
            r"\b(?:tri|teoria\s+de\s+resposta\s+ao\s+item|coer[eê]ncia\s+pedag[oó]gica|"
            r"quest[oõ]es\s+f[aá]ceis|quest[oõ]es\s+dif[ií]ceis|chutar|chute)\b"
        ),
        responses=(
            "A TRI (Teoria de Resposta ao Item) valoriza muito a coerência pedagógica: acertar as questões fáceis e médias protege sua nota! Você costuma pular questões muito longas ou difíceis na primeira leitura?",
            "Entender a TRI muda a estratégia de prova: errar uma questão fácil por descuido pesa bem mais do que errar uma difícil. Como você identifica quais questões fazer primeiro?",
            "Nos seus simulados, você analisa se os erros aconteceram em questões fáceis (que derrubam a TRI) ou em questões difíceis?",
            "Que estratégia você usa quando empaca por mais de 3 minutos em uma questão difícil?",
        ),
        memorize=True,
        memory_templates=(
            "Antes conversamos sobre a TRI. Como você pretende aplicar a priorização de questões fáceis e médias no seu próximo simulado?",
        ),
    ),
    Rule(
        name="revisao_espacada",
        priority=87,
        keywords=("revisão espaçada", "revisão", "revisar", "flashcards", "anki", "caderno de erros"),
        pattern=_compile(
            r"\b(?:revis[aã]o\s+espa[cç]ada|revis[aã]o|revisar|revis[oõ]es|"
            r"flashcards?|anki|caderno\s+de\s+erros|curva\s+do\s+esquecimento|memoriza[cç][aã]o)\b"
        ),
        responses=(
            "A revisão espaçada (por exemplo, em ciclos de 1, 7 e 30 dias) e o caderno de erros são poderosos para fixar conteúdo. Como você revisa hoje o que estudou semanas atrás?",
            "Em vez de apenas reler resumos passivamente, você tem usado revisão ativa com questões ou flashcards?",
            "Você mantém um caderno de erros anotando o motivo de cada erro (falta de base, interpretação ou distração)?",
            "Em qual dia da semana você poderia reservar um bloco fixo só para revisão espaçada?",
        ),
        memorize=True,
        memory_templates=(
            "Você comentou antes sobre revisão. Já definiu como vai encaixar a revisão espaçada ou o caderno de erros na sua semana?",
        ),
    ),
    Rule(
        name="gestao_tempo_prova",
        priority=87,
        keywords=("tempo de prova", "gestão de tempo", "sem tempo", "gabarito", "cartão resposta"),
        pattern=_compile(
            r"\b(?:gest[aã]o\s+de\s+tempo|tempo\s+de\s+prova|sem\s+tempo|"
            r"falta\s+de\s+tempo|gabarito|cart[aã]o\s+resposta|primeiro\s+dia|"
            r"segundo\s+dia|dia\s+da\s+prova|cronometrar|estrat[eé]gia\s+de\s+prova)\b"
        ),
        responses=(
            "A gestão de tempo é decisiva no ENEM: são em média cerca de 3 minutos por questão, além da redação e do gabarito. Você já cronometra seus treinos?",
            "Em qual dos dois dias de prova você sente mais pressão com o relógio: no 1º dia (Linguagens, Humanas e Redação) ou no 2º dia (Natureza e Matemática)?",
            "Uma tática útil é fazer a prova em duas rodadas: primeiro as fáceis/médias e depois as trabalhosas. Já testou isso em um simulado completo?",
            "Quanto tempo antes do fim da prova você costuma reservar para preencher o cartão-resposta com calma?",
        ),
    ),
    Rule(
        name="simulados_provas_antigas",
        priority=86,
        keywords=("simulado", "simulados", "prova antiga", "provas antigas", "questões antigas"),
        pattern=_compile(
            r"\b(?:simulados?|provas?\s+antigas?|edi[cç][oõ]es\s+anteriores|"
            r"quest[oõ]es\s+antigas?|banco\s+de\s+quest[oõ]es|acertos|corrigir\s+simulado)\b"
        ),
        responses=(
            "Resolver provas antigas do ENEM (incluindo o ENEM PPL) é a melhor forma de dominar o estilo da banca! Com que frequência você faz simulados?",
            "Depois de terminar um simulado, você dedica tempo para corrigir cada erro e classificar a causa dele?",
            "Qual foi a sua média de acertos no último simulado e qual área teve mais margem para crescer?",
            "Você tem simulado as condições reais do dia da prova (horário, silêncio, sem celular e com folha de redação)?",
        ),
        memorize=True,
        memory_templates=(
            "Há pouco você falou sobre simulados e provas antigas. Quando está planejado o seu próximo simulado cronometrado?",
        ),
    ),
    Rule(
        name="cronograma_rotina",
        priority=84,
        keywords=("cronograma", "rotina", "planejamento", "horário", "ciclo de estudos", "organizar"),
        pattern=_compile(
            r"\b(?:cronograma|rotina|planejamento|hor[aá]rios?|agenda|"
            r"ciclo\s+de\s+estudos|metas?|organizar\s+os\s+estudos|plano\s+de\s+estudos|"
            r"quantas\s+horas)\b"
        ),
        responses=(
            "Um bom cronograma para o ENEM precisa caber na sua realidade e equilibrar teoria, exercícios, redação e descanso. Quantas horas líquidas por dia você tem disponíveis de verdade?",
            "Você prefere um cronograma rígido por horário ou um ciclo de estudos flexível por metas diárias?",
            "No seu planejamento atual, as matérias com maior peso para o seu curso estão recebendo mais tempo?",
            "O que costuma atrapalhar o cumprimento do seu cronograma ao longo da semana?",
        ),
        memorize=True,
        memory_templates=(
            "Antes conversamos sobre o seu cronograma de estudos. Qual ajuste simples deixaria a sua rotina mais sustentável nesta semana?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 4: As 4 grandes áreas do conhecimento cobradas no ENEM (84 - 85)
    # Tópicos específicos de Matemática entram antes da regra geral para
    # responder diretamente sobre o assunto citado pelo estudante.
    # ------------------------------------------------------------------
    # Combinatória ganhou regra própria porque cai muito e costuma gerar dúvida nas fórmulas.
    Rule(
        name="matematica_combinatoria",
        priority=85,
        keywords=("análise combinatória", "combinatória", "permutação", "arranjo", "combinação"),
        pattern=_compile(
            r"\b(?:an[aá]lise\s+combinat[oó]ria|combinat[oó]ria|"
            r"permuta[cç][aã]o|arranjo|combina[cç][aã]o|princ[ií]pio\s+multiplicativo|fatorial)\b"
        ),
        responses=(
            "Em Análise Combinatória no ENEM, o segredo é focar primeiro no raciocínio lógico (princípio multiplicativo e entender se a ordem importa ou não) antes de sair aplicando fórmulas. Onde você costuma travar mais?",
            "Análise Combinatória costuma ficar bem mais clara quando você começa montando os espaços das possibilidades na lógica. Você tem mais dúvida na hora de diferenciar arranjo, combinação e permutação?",
            "Para ganhar confiança em Análise Combinatória, vale começar pelas questões mais diretas de contagem das provas antigas do ENEM. Como está a sua base nesse tipo de raciocínio?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre Análise Combinatória: você gostaria de separar algumas questões fáceis de contagem do ENEM para praticar nesta semana?",
        ),
    ),
    # Captura outros temas clássicos de Matemática pelo nome para não devolver resposta genérica.
    Rule(
        name="matematica_topico",
        priority=85,
        keywords=("geometria", "porcentagem", "probabilidade", "função", "regra de três", "estatística"),
        pattern=_compile(
            r"\b(porcentagem|regra\s+de\s+tr[eê]s|raz[aã]o\s+e\s+propor[cç][aã]o|"
            r"geometria(?:\s+plana|\s+espacial)?|fun[cç][aã]o|fun[cç][oõ]es|"
            r"probabilidade|estat[ií]stica|gr[aá]ficos?|logaritmo|trigonometria|equa[cç][aã]o)\b"
        ),
        responses=(
            "Focar em {0} é uma excelente escolha — esse tema tem alta incidência no ENEM! Em {0}, sua maior dificuldade tem sido interpretar o enunciado ou desenvolver os cálculos?",
            "Para evoluir em {0}, combinar uma revisão rápida dos conceitos com questões antigas do ENEM funciona muito bem. Como está o seu desempenho em {0} hoje?",
            "Sobre {0}: você já percebeu algum padrão específico de erro que costuma repetir nesse assunto?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre {0}: já conseguiu planejar uma lista de exercícios do ENEM focada nesse assunto?",
        ),
    ),
    Rule(
        name="matematica",
        priority=84,
        keywords=("matemática", "exatas", "cálculos"),
        pattern=_compile(r"\b(?:matem[aá]tica|exatas|c[aá]lculos?)\b"),
        responses=(
            "Matemática e suas Tecnologias é a área que mais alavanca a nota na TRI! Como está a sua base em assuntos de altíssima incidência como razão, proporção, porcentagem e geometria?",
            "Nas questões de Matemática do ENEM, sua maior barreira tem sido interpretar o enunciado ou executar os cálculos e fórmulas?",
            "Você tem treinado listas diárias com pelo menos 10 questões de Matemática para ganhar velocidade e confiança?",
            "Qual tópico específico de Matemática você quer dominar primeiro para subir seus acertos?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre Matemática: já escolheu o tema prioritário para praticar em exercícios hoje?",
        ),
    ),
    Rule(
        name="ciencias_natureza",
        priority=84,
        keywords=("ciências da natureza", "natureza", "física", "química", "biologia"),
        pattern=_compile(
            r"\b(?:ci[eê]ncias\s+da\s+natureza|natureza|f[ií]sica|qu[ií]mica|"
            r"biologia|ecologia|gen[eé]tica|citologia|estequiometria|"
            r"eletrodin[aâ]mica|cinem[aá]tica|termologia|ondulat[oó]ria|org[aâ]nica)\b"
        ),
        responses=(
            "Em Ciências da Natureza (Física, Química e Biologia), o ENEM cobra muito a aplicação dos conceitos no cotidiano. Qual dessas três disciplinas exige mais atenção sua hoje?",
            "Temas como Ecologia, Eletrodinâmica, Ondulatória e Química Orgânica aparecem quase todo ano. Como está seu desempenho neles?",
            "Quando estuda Ciências da Natureza, você consegue ligar a teoria aos gráficos, experimentos e situações-problema das questões?",
            "Qual matéria de Natureza você sente que precisa reforçar a base antes de partir para questões mais complexas?",
        ),
        memorize=True,
        memory_templates=(
            "Voltando a Ciências da Natureza: qual frente (Física, Química ou Biologia) você pretende priorizar na próxima sessão de estudos?",
        ),
    ),
    Rule(
        name="ciencias_humanas",
        priority=84,
        keywords=("ciências humanas", "humanas", "história", "geografia", "filosofia", "sociologia"),
        pattern=_compile(
            r"\b(?:ci[eê]ncias\s+humanas|humanas|hist[oó]ria|geografia|"
            r"filosofia|sociologia|geopol[ií]tica|brasil\s+col[oô]nia|"
            r"era\s+vargas|ditadura|iluminismo|cidadania|globaliza[cç][aã]o)\b"
        ),
        responses=(
            "Ciências Humanas no ENEM combina leitura cuidadosa de textos-base com contexto histórico, geográfico e filosófico. Qual disciplina (História, Geografia, Filosofia ou Sociologia) mais te desafia?",
            "Você costuma ficar em dúvida entre duas alternativas muito parecidas nas questões de Humanas?",
            "Ao resolver Humanas, já testou ler primeiro o comando da questão antes do texto-base para direcionar a leitura?",
            "Como você tem estudado os conceitos de Filosofia e Sociologia — eles também rendem ótimos repertórios para a redação!",
        ),
        memorize=True,
        memory_templates=(
            "Antes comentamos sobre Ciências Humanas. Como você pode conectar os temas estudados lá com possíveis argumentos de redação?",
        ),
    ),
    Rule(
        name="linguagens",
        priority=84,
        keywords=("linguagens", "português", "literatura", "interpretação de texto", "inglês", "espanhol"),
        pattern=_compile(
            r"\b(?:linguagens|portugu[eê]s|literatura|interpreta[cç][aã]o(?:\s+de\s+texto)?|"
            r"artes|ingl[eê]s|espanhol|l[ií]ngua\s+estrangeira|figuras\s+de\s+linguagem|"
            r"g[eê]neros?\s+textuais?|fun[cç][oõ]es\s+da\s+linguagem|modernismo|gram[aá]tica)\b"
        ),
        responses=(
            "Em Linguagens e suas Tecnologias, a prova é longa e exige muita resistência de leitura e atenção aos distratores. O que mais te cansa nessa área?",
            "Na interpretação de texto do ENEM, você costuma eliminar alternativas extrapoladas ou fora do comando da questão?",
            "Como você tem treinado Literatura, funções da linguagem e língua estrangeira (Inglês ou Espanhol) nos seus simulados?",
            "Você percebe que seus erros em Linguagens vêm mais do cansaço de leitura ou de conceitos específicos da disciplina?",
        ),
        memorize=True,
        memory_templates=(
            "Lembrando do que falamos sobre Linguagens: você tem praticado leitura ativa em blocos de questões cronometrados?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 5: Lado emocional, travas de estudo e objetivo de curso (78 - 86)
    # Procrastinação, ansiedade e cansaço ficam um pouco acima de "rotina"
    # porque, se o aluno diz estar exausto, acolher isso vem primeiro.
    # ------------------------------------------------------------------
    Rule(
        name="procrastinacao",
        priority=86,
        keywords=("procrastinação", "procrastinar", "preguiça", "celular", "redes sociais", "adiar"),
        pattern=_compile(
            r"\b(?:procrastina[cç][aã]o|procrastinar|procrastinando|procrastino|"
            r"pregui[cç]a|adiar|adiando|enrolando|celular|redes\s+sociais|"
            r"instagram|tiktok|youtube)\b"
        ),
        responses=(
            "A procrastinação geralmente aparece quando a tarefa parece grande ou desconfortável demais. O que você costuma fazer quando evita começar a estudar?",
            "Já experimentou a regra dos 10 minutos — combinar consigo mesmo de estudar apenas 10 minutos com o celular em outro cômodo só para vencer a inércia?",
            "Qual matéria ou atividade faz você procrastinar com mais frequência?",
            "Que gatilho de distração (como notificações ou abas abertas) você poderia remover do seu ambiente de estudo hoje?",
        ),
        memorize=True,
        memory_templates=(
            "Antes você mencionou procrastinação. Qual pequena barreira contra distrações você pode testar na sua próxima sessão de estudos?",
        ),
    ),
    Rule(
        name="ansiedade_pre_prova",
        priority=86,
        keywords=("ansiedade", "ansioso", "nervoso", "medo", "branco", "pressão", "inseguro"),
        pattern=_compile(
            r"\b(?:ansiedade|ansios[oa]|nervos[oa]|medo|p[aâ]nico|branco\s+na\s+prova|"
            r"dar\s+branco|press[aã]o|insegur[oa]|inseguran[cç]a|preocupad[oa]|"
            r"preocupa[cç][aã]o|cobran[cç]a)\b"
        ),
        responses=(
            "Sentir ansiedade na preparação para o ENEM é muito comum, porque essa prova envolve sonhos importantes. O que mais tem gerado essa pressão em você hoje?",
            "Quando a ansiedade aperta durante os estudos ou simulados, que pensamento costuma surgir primeiro?",
            "Treinar em ambiente parecido com o da prova ajuda a reduzir o medo do 'branco'. Além dos estudos, você tem reservado momentos reais de pausa e respiração?",
            "Que parte da sua preparação está sob o seu controle hoje para transformar essa preocupação em ação concreta?",
        ),
        memorize=True,
        memory_templates=(
            "Há pouco você falou sobre ansiedade pré-prova. Como está o seu nível de calma depois de refletir sobre seu plano de estudos?",
        ),
    ),
    Rule(
        name="cansaco_estudos",
        priority=86,
        keywords=("cansado", "cansaço", "exausto", "esgotado", "burnout", "sono", "dormir"),
        pattern=_compile(
            r"\b(?:cansad[oa]|cansa[cç]o|exaust[oa]|esgotad[oa]|burnout|"
            r"sono|dormir|dormindo|sobrecarga|sobrecarregad[oa]|sem\s+energia|fadiga)\b"
        ),
        responses=(
            "O cérebro consolida a memória justamente durante o descanso e o sono! Como têm sido suas noites de sono e seus intervalos de pausa?",
            "Estudar no limite do esgotamento derruba o rendimento. Você tem tirado pelo menos um período livre na semana sem culpa?",
            "Quando percebe que o cansaço bateu forte, você prefere reduzir a carga do dia para fazer menos com qualidade ou insiste sem render?",
            "Qual pequeno ajuste na sua rotina de descanso ajudaria você a estudar com mais clareza amanhã?",
        ),
    ),
    Rule(
        name="falta_foco",
        priority=85,
        keywords=("foco", "concentração", "concentrar", "distração", "disperso", "pomodoro"),
        pattern=_compile(
            r"\b(?:foco|concentra[cç][aã]o|concentrar|distra[ií]d[oa]|distra[cç][aã]o|"
            r"distra[cç][oõ]es|dispers[oa]|pomodoro|aten[cç][aã]o|perco\s+o\s+foco)\b"
        ),
        responses=(
            "Para melhorar o foco, alternar blocos curtos de concentração (como Pomodoro 25/5 ou 45/10) costuma funcionar muito bem. Em quanto tempo você sente sua atenção cair?",
            "Como está o seu ambiente físico na hora de estudar — mesa organizada, água por perto e celular longe?",
            "Você percebe que perde o foco mais em aulas longas ou quando está resolvendo questões?",
            "Que técnica de estudo ativo (anotar perguntas, resolver exercícios ou explicar em voz alta) poderia manter sua mente mais engajada?",
        ),
    ),
    Rule(
        name="desmotivacao_atraso",
        priority=80,
        keywords=("desanimado", "desmotivado", "desistir", "atrasado", "matéria acumulada", "travado"),
        pattern=_compile(
            r"\b(?:desanimad[oa]|desmotivad[oa]|des[aâ]nimo|desistir|sem\s+motiva[cç][aã]o|"
            r"travad[oa]|atrasad[oa]|mat[eé]ria\s+acumulada|acumulad[oa]|perdido|perdida)\b"
        ),
        responses=(
            "Quando a matéria acumula ou o desânimo bate, tentar recuperar tudo de uma vez só trava ainda mais. Que tal escolher apenas os 2 assuntos mais cobrados no ENEM para recomeçar?",
            "A constância imperfeita vence a perfeição paralisante! O que fez você se sentir desanimado ou atrasado nos últimos dias?",
            "Se hoje você pudesse cumprir apenas UMA micro-meta de estudo para recuperar o embalo, qual seria?",
            "Lembrar do motivo pelo qual você está fazendo o ENEM ajuda a recalibrar a rota. O que você mais deseja conquistar com essa aprovação?",
        ),
    ),
    Rule(
        name="objetivo_sisu_curso",
        priority=78,
        keywords=("sisu", "prouni", "fies", "nota de corte", "curso", "aprovação", "universidade", "medicina"),
        pattern=_compile(
            r"\b(?:sisu|prouni|fies|nota\s+de\s+corte|aprova[cç][aã]o|passar|"
            r"faculdade|universidade|curso|medicina|direito|engenharia|computa[cç][aã]o|"
            r"psicologia|federal|vestibular)\b"
        ),
        responses=(
            "Ter clareza sobre o curso e a nota de corte ajuda muito a direcionar o esforço! Você já consultou os pesos de cada área do ENEM na universidade que deseja?",
            "Conhecer os pesos do SiSU/ProUni permite investir mais horas exatamente onde cada ponto vale mais. Qual área tem maior peso para o seu objetivo?",
            "Quanto falta hoje entre a sua média nos simulados e a nota de corte que você almeja?",
            "Que plano de ação mensal deixaria você mais perto dessa aprovação?",
        ),
        memorize=True,
        memory_templates=(
            "Você comentou antes sobre seu objetivo de aprovação no ENEM. As matérias de maior peso para o seu curso estão bem distribuídas na sua semana?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 6: Reflexões pessoais, exageros ("sempre"/"nunca") e porquês (66 - 74)
    # Aqui a reflexão de pronomes brilha bastante devolvendo a fala do aluno.
    # ------------------------------------------------------------------
    Rule(
        name="eu_sinto",
        priority=74,
        keywords=("eu sinto", "sinto-me", "me sinto"),
        pattern=_compile(r"(?:\beu\s+)?(?:me\s+)?sinto(?:-me)?\s+(.+)"),
        responses=(
            "Com que frequência você sente {0} durante a sua preparação para o ENEM?",
            "O que na sua rotina de estudos faz você sentir {0}?",
            "Quando você percebe que sente {0}, o que costuma fazer para lidar com isso?",
            "Me conte um pouco mais sobre sentir {0} — isso acontece em alguma matéria específica?",
        ),
        memorize=True,
        memory_templates=(
            "Antes você disse que sente {0}. Como podemos ajustar sua rotina para melhorar isso?",
        ),
    ),
    Rule(
        name="eu_quero",
        priority=73,
        keywords=("eu quero", "queria", "desejo", "gostaria de"),
        pattern=_compile(
            r"(?:\beu\s+)?(?:quero|queria|desejo|gostaria\s+de)\s+(.+)"
        ),
        responses=(
            "Ótima meta! Qual é o primeiro passo concreto que você pode dar hoje para {0}?",
            "O que mudaria na sua preparação se você conseguisse {0} já neste mês?",
            "O que tem te impedido até agora de {0}?",
            "De que recursos ou hábitos você precisa para {0} com consistência?",
        ),
        memorize=True,
        memory_templates=(
            "Há pouco você falou que gostaria de {0}. Já conseguiu transformar isso em uma meta semanal?",
        ),
    ),
    Rule(
        name="eu_preciso",
        priority=72,
        keywords=("eu preciso", "preciso de"),
        pattern=_compile(r"(?:\beu\s+)?preciso\s+(?:de\s+)?(.+)"),
        responses=(
            "Por que você sente que precisa de {0} neste momento da preparação?",
            "Como você pode organizar a sua semana para garantir {0}?",
            "Entre todas as prioridades do ENEM, em que posição {0} está hoje para você?",
            "O que você já tentou fazer em relação a {0}?",
        ),
    ),
    Rule(
        name="sempre",
        priority=70,
        keywords=("sempre", "toda vez", "o tempo todo"),
        pattern=_compile(r"\b(?:sempre|toda\s+vez|o\s+tempo\s+todo)\b"),
        responses=(
            "Você consegue citar um exemplo recente de estudo ou simulado em que isso aconteceu?",
            "Quando parece que algo ocorre 'sempre', mapear o padrão ajuda a quebrá-lo. Em que momento exato isso costuma disparar?",
            "Será que acontece sem nenhuma exceção, ou há algum dia em que o estudo flui melhor?",
            "O que você poderia fazer diferente na próxima vez para quebrar esse padrão?",
        ),
    ),
    Rule(
        name="nunca",
        priority=70,
        keywords=("nunca", "jamais"),
        pattern=_compile(r"\b(?:nunca|jamais)\b"),
        responses=(
            "Cuidado com o 'nunca'! Habilidades de estudo e resolução de prova se constroem com método e prática. O que te levou a pensar assim?",
            "Nunca mesmo? Não houve nenhuma questão ou tema em que você já percebeu evolução?",
            "Se você tratasse isso como 'ainda não domino' em vez de 'nunca', qual seria o primeiro passo?",
            "Que mudança de método poderia mostrar que você é capaz de evoluir nisso?",
        ),
    ),
    Rule(
        name="porque_causa",
        priority=68,
        keywords=("porque", "por causa de", "pois"),
        pattern=_compile(r"\b(?:porque|por\s+causa\s+de|pois)\s+(.+)"),
        responses=(
            "Você acha que {0} é o fator principal ou existem outros pontos interferindo nos seus estudos?",
            "Como você poderia contornar ou reduzir o impacto de {0} na sua rotina?",
            "Se conseguisse resolver {0}, o quanto isso destravaria sua preparação para o ENEM?",
            "Além de {0}, há mais alguma barreira atrapalhando seu desempenho?",
        ),
    ),
    Rule(
        name="por_que_pergunta",
        priority=66,
        keywords=("por que",),
        pattern=_compile(r"\bpor\s+que\s+(.+)"),
        responses=(
            "Boa reflexão! Na sua visão de estudante, por que {0}?",
            "O que você observou nos seus últimos treinos sobre por que {0}?",
            "Se investigarmos seus erros e acertos recentes, o que explicaria por que {0}?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 7: Padrões mais amplos e respostas curtas (15 - 58)
    # Só entram em cena se nenhum tema específico do ENEM tiver casado antes.
    # ------------------------------------------------------------------
    # Quando o estudante responde que a base "não vai bem" ou "tá ruim", acolhemos e sugerimos reconstruir a base.
    Rule(
        name="base_fraca_desempenho",
        priority=60,
        keywords=("não vai bem", "vai mal", "tá ruim", "fraca", "péssima", "horrível"),
        pattern=_compile(
            r"\b(?:n[aã]o\s+vai\s+bem|vai\s+mal|t[aá]\s+ruim|est[aá]\s+ruim|"
            r"muito\s+ruim|p[eé]ssim[oa]|horr[ií]vel|frac[oa]|n[aã]o\s+t[aá]\s+bo[am]|"
            r"n[aã]o\s+est[aá]\s+bo[am]|mal\s+demais|zero\s+base)\b"
        ),
        responses=(
            "Tudo bem reconhecer isso — identificar onde a base está fraca é o melhor ponto de partida! Em vez de pular para questões difíceis, que tal começar hoje por 5 a 10 questões fáceis de provas antigas, corrigindo cada passo com calma?",
            "Sem problema! Quando um assunto não vai bem ainda, voltar aos fundamentos e praticar exercícios simples logo em seguida ajuda muito. Você prefere revisar primeiro uma explicação curta ou ir direto para exercícios resolvidos?",
            "Reconhecer que precisa fortalecer a base já mostra clareza no seu plano. Qual seria um bloco curto (de 25 a 30 minutos) que você consegue dedicar a isso hoje?",
        ),
    ),
    Rule(
        name="eu_estou",
        priority=58,
        keywords=("eu estou", "estou", "tô"),
        pattern=_compile(r"(?:\beu\s+)?(?:estou|t[oô])\s+(.+)"),
        responses=(
            "Há quanto tempo você está {0} nos seus estudos?",
            "O que levou você a ficar {0}?",
            "O que você acha que ajudaria a lidar melhor com o fato de estar {0}?",
            "Como estar {0} tem impactado o seu rendimento para o ENEM?",
        ),
        memorize=True,
        memory_templates=(
            "Mais cedo você contou que está {0}. O que mudou na sua visão sobre isso?",
        ),
    ),
    Rule(
        name="eu_sou",
        priority=56,
        keywords=("eu sou", "sou"),
        pattern=_compile(r"(?:\beu\s+)?sou\s+(.+)"),
        responses=(
            "Por que você se define como {0} na hora de estudar?",
            "Você acha que ser {0} é algo fixo ou uma habilidade que pode ser treinada até o ENEM?",
            "Como essa característica de ser {0} influencia seus resultados em simulados?",
        ),
    ),
    Rule(
        name="eu_tenho",
        priority=54,
        keywords=("eu tenho", "tenho"),
        pattern=_compile(r"(?:\beu\s+)?tenho\s+(.+)"),
        responses=(
            "Como você tem lidado com o fato de ter {0} na sua rotina de vestibulando?",
            "Conte-me mais sobre {0} — como isso interfere no seu plano de estudos?",
            "De que maneira você pode usar ou gerenciar {0} a favor da sua preparação?",
        ),
        memorize=True,
        memory_templates=(
            "Antes você mencionou que tem {0}. Quer traçar uma ação prática para esse ponto?",
        ),
    ),
    Rule(
        name="eu_acho_penso",
        priority=52,
        keywords=("eu acho que", "eu penso que", "eu acredito que"),
        pattern=_compile(
            r"(?:\beu\s+)?(?:acho|penso|acredito|imagino)\s+que\s+(.+)"
        ),
        responses=(
            "Quais evidências dos seus treinos ou simulados mostram que {0}?",
            "O que faz você acreditar que {0}?",
            "Existe outra maneira de testar na prática se {0}?",
        ),
    ),
    Rule(
        name="voce_mentora",
        priority=48,
        keywords=("você",),
        pattern=_compile(r"\b(?:voc[eê]|vc)\s+(.+)"),
        responses=(
            "Meu papel aqui é te ajudar a pensar com estratégia! Por que você mencionou que eu {0}?",
            "Como podemos transformar isso — que eu {0} — em um próximo passo útil para o seu ENEM?",
            "O foco aqui é o seu plano de aprovação. Como você gostaria de avançar agora?",
        ),
    ),
    Rule(
        name="meu_minha",
        priority=42,
        keywords=("meu", "minha", "meus", "minhas"),
        pattern=_compile(r"\b(meus?|minhas?)\s+(.+)"),
        responses=(
            "Conte-me mais sobre {0} {1} na sua rotina para o ENEM.",
            "Como {0} {1} tem influenciado seus resultados nos estudos?",
            "Que melhoria específica você gostaria de fazer em {0} {1}?",
        ),
        memorize=True,
        memory_templates=(
            "Anteriormente você citou {0} {1}. Quer revisar como melhorar esse ponto?",
        ),
    ),
    Rule(
        name="talvez_incerteza",
        priority=35,
        keywords=("talvez", "não sei", "quem sabe", "duvido"),
        pattern=_compile(
            r"\b(?:talvez|quem\s+sabe|n[aã]o\s+sei|duvido|incerto|indecis[oa])\b"
        ),
        responses=(
            "Tudo bem ainda estar em dúvida! Qual dado (como um simulado diagnóstico ou a grade de pesos) ajudaria você a decidir?",
            "Quando não temos certeza, testar um plano simples por 1 semana já traz respostas. O que você toparia testar?",
            "O que falta esclarecer para você se sentir mais seguro nessa decisão de estudo?",
        ),
    ),
    Rule(
        name="sim_afirmacao",
        priority=25,
        keywords=("sim", "claro", "com certeza", "exatamente", "verdade"),
        pattern=_compile(
            r"^(?:sim|claro|com\s+certeza|exato|exatamente|verdade|"
            r"concordo|[eé]\s+verdade|pois\s+[eé]|isso\s+mesmo|uhum)$"
        ),
        responses=(
            "Ótimo! Então qual vai ser o primeiro passo prático que você vai colocar na sua rotina a partir de hoje?",
            "Perfeito! Se aparecer alguma dúvida ou trava enquanto você coloca isso em prática, pode me contar aqui.",
            "Excelente clareza! Tem mais algum ponto da sua preparação que você gostaria de organizar agora?",
        ),
    ),
    Rule(
        name="nao_negacao",
        priority=25,
        keywords=("não", "negativo", "de jeito nenhum"),
        pattern=_compile(
            r"^(?:n[aã]o|negativo|de\s+jeito\s+nenhum|nem\s+pensar|nada\s+disso|ainda\s+n[aã]o)$"
        ),
        responses=(
            "Sem problema! O que você prefere ajustar ou experimentar no lugar disso?",
            "Entendi. O que tem dificultado colocar isso em prática na sua preparação?",
            "Tudo bem — me conta como você prefere organizar seus estudos hoje para adaptarmos a estratégia.",
        ),
    ),
    Rule(
        name="pergunta_aberta",
        priority=15,
        keywords=("o que", "como", "qual", "onde", "quando", "quem"),
        pattern=_compile(
            r"^(?:o\s+que|como|qual|quais|onde|quando|quem)\s+(.+)"
        ),
        responses=(
            "Boa pergunta! Antes de definirmos uma tática, como você tem lidado com isso nos seus estudos até hoje?",
            "O que você já testou para responder a essa dúvida na sua preparação para o ENEM?",
            "Em qual matéria ou etapa da prova essa dúvida mais aparece para você?",
        ),
    ),
)

# Quando nada casa e a memória está vazia, puxamos uma dessas perguntas neutras
# para manter o papo vivo dentro do contexto do ENEM.
FALLBACK_RESPONSES: tuple[str, ...] = (
    "Interessante! Como isso se conecta com a sua rotina de preparação para o ENEM?",
    "Pode me contar um pouco mais? Quero entender melhor como isso impacta seus estudos.",
    "Entendi. Se você fosse transformar esse ponto em uma meta para esta semana, qual seria?",
    "Qual área do ENEM (Redação, Linguagens, Humanas, Natureza ou Matemática) mais se relaciona com o que você está pensando agora?",
    "Continue me contando — qual é o maior obstáculo que você quer destravar hoje nos estudos?",
    "Acompanho o seu raciocínio. Como você avalia seu progresso nessa parte da preparação?",
    "Quer que a gente foque isso em estratégia de prova, organização do cronograma ou prática de questões?",
)

# Se o estudante só apertar Enter sem digitar nada, a ATENA responde de boa.
EMPTY_INPUT_RESPONSES: tuple[str, ...] = (
    "Não recebi nenhuma mensagem. Pode me contar sua dúvida sobre redação, matérias ou rotina do ENEM!",
    "Tudo bem pensar um pouco. Quando quiser, escreva qual desafio dos estudos você quer destravar agora.",
    "Estou por aqui! Quer conversar sobre cronograma, redação, simulados ou alguma matéria do ENEM?",
)

# Frases de encerramento usadas quando o aluno digita "sair", "tchau", "encerrar programa" ou dá Ctrl+C.
FAREWELL_RESPONSES: tuple[str, ...] = (
    "Ótima conversa! Bons estudos, mantenha a constância e conte comigo sempre que precisar ajustar sua rota para o ENEM!",
    "Encerramos nossa mentoria por hoje. Foco no processo, descanso de qualidade e excelente preparação para o ENEM!",
    "Até a próxima sessão de estudos! Um passo consistente por dia leva você mais perto da aprovação no ENEM!",
)
