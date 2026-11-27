"""Base de regras e respostas da ATENA — Mentora de Alta Performance para o ENEM.

Aqui fica o "cérebro" conversacional do projeto, inspirado no script original
do ELIZA (Joseph Weizenbaum, 1966), mas com a personalidade direta, enérgica e
focada em método de verdade (estilo papo reto de alta performance para o ENEM):
estudo ativo, raciocínio na raiz, provas antigas, correção cirúrgica de erros e
disciplina acima de motivação.

Como as prioridades funcionam na prática:
- Quanto maior o número em `priority`, mais cedo a regra é testada.
- Bloqueios diretos com captura de frase ("não consigo...", "não entendo...",
  "tenho dificuldade em...") e temas bem específicos do ENEM (Proposta de
  Intervenção, Repertório, TRI, Redação, Revisão Espaçada, etc.) vêm antes de
  padrões mais soltos como "eu estou" ou "sim"/"não".
- Quando uma regra tem `memorize=True`, a ATENA guarda um gancho sobre aquele
  assunto para cobrar o estudante depois caso ele mande algo sem padrão claro.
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


# Nossas 45 regras voltadas para alta performance no ENEM.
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
            "Fala! Bora para cima. Sem enrolação: qual é a meta real que você quer bater nos estudos hoje?",
            "Opa, chegou na hora! Hoje o papo é reto: vamos atacar Redação, alguma área do ENEM ou ajustar seu método de estudo?",
            "Salve! Quem quer nota alta no ENEM não perde tempo. Qual matéria ou gargalo está te travando agora?",
            "Bora trabalhar! Me diz direto ao ponto: o que está separando você dos 800+ no ENEM hoje?",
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
            "Papo reto: por que você acha que não consegue {0}?",
            "Calma, sem drama — em qual passo exato você trava quando tenta {0}?",
            "Esquece o 'não consigo'. Qual é o menor passo técnico que você pode executar hoje para começar a {0}?",
            "Você já sentou com método para quebrar a tarefa de {0} em partes menores, ou só tentou na força bruta?",
        ),
        memorize=True,
        memory_templates=(
            "Ei, não esqueci não: há pouco você disse que não consegue {0}. Qual vai ser o treino prático dessa semana para resolver isso de vez?",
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
            "Vamos na raiz do problema: o que exatamente em {0} ainda não fechou na sua cabeça?",
            "Quando você estuda {0}, está tentando entender o porquê das coisas ou só decorando fórmula e macete?",
            "Normal travar quando falta base! Qual conceito anterior você acha que está furado e te impede de dominar {0}?",
            "Se eu te pedir para explicar {0} do zero com suas próprias palavras, em que ponto exato o raciocínio quebra?",
        ),
        memorize=True,
        memory_templates=(
            "Voltando naquele ponto: antes você falou que não entende {0}. Já separou um bloco de estudo ativo na base desse assunto?",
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
            "Fechou, vamos atacar {0} na raiz! Em {0}, você está travando mais na base teórica ou na hora de resolver questões do ENEM?",
            "Bora destravar {0} agora! Me diz sem rodeio: qual parte exata de {0} faz você errar nas provas?",
            "Show, foco total em {0}! Você já tentou resolver questões fáceis de provas antigas sobre {0} para ver onde o raciocínio quebra?",
            "Papo reto sobre {0}: você está tentando entender a lógica de verdade ou só decorando fórmula pronta?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre {0} que você trouxe para a mesa: já separou uma bateria de questões do ENEM só disso para treinar hoje?",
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
            "Beleza, identificar o ponto fraco já é metade do jogo! Essa dificuldade em {0} está na base teórica ou na hora de encarar questão do ENEM?",
            "Sem fugir do assunto: há quanto tempo você arrasta essa trava em {0} e quantas questões disso já resolveu de verdade?",
            "Quem sobe nota ataca o ponto fraco. Quais são os 3 erros que mais se repetem quando você faz {0}?",
            "Se você colocar 30 minutos de estudo focado e ativo em {0} duas vezes na semana, em um mês o jogo muda. Topa encaixar isso?",
        ),
        memorize=True,
        memory_templates=(
            "Lembra da sua dificuldade em {0}? Me diz: qual é a próxima bateria de questões disso que você vai encarar?",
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
            "Competência 5 é ponto garantido para quem tem método: agente, ação, meio/modo, efeito e detalhamento. Qual desses 5 você está deixando escapar na conclusão?",
            "Papo reto: sua proposta de intervenção resolve de verdade os problemas que você levantou no D1 e no D2, ou é uma receita genérica jogada no final?",
            "Checa sua última conclusão comigo: o agente está bem específico (tipo um Ministério) e o meio/modo entra claro com 'por meio de'?",
            "Não dá para improvisar conclusão nos últimos 10 minutos! Você já planeja a intervenção no projeto de texto antes de começar a escrever?",
        ),
        memorize=True,
        memory_templates=(
            "Antes falamos da proposta de intervenção. Já montou seu checklist mental dos 5 elementos para não perder 40 pontos de bobeira?",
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
            "Esquece essa história de decorar 50 citações soltas e forçar a barra! Repertório bom tem que ser legitimado, pertinente e produtivo. Você realmente conecta a referência ao seu argumento?",
            "Quer jogo inteligente? Monta 2 repertórios sólidos por grande eixo temático (educação, saúde, tecnologia, meio ambiente) e aprende a usar com profundidade. Qual eixo mais te trava?",
            "Cuidado com repertório coringa mal encaixado — o corretor percebe na hora! Como você amarra a citação à sua tese no desenvolvimento?",
            "Você está construindo bagagem de verdade com livros, história e sociologia, ou só copiando frase pronta de internet?",
        ),
        memorize=True,
        memory_templates=(
            "Voltando ao repertório sociocultural: qual eixo temático você vai estudar com profundidade nesta semana?",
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
            "Redação 960+ não é sorte, é engenharia nas 5 competências (C1 norma culta, C2 tema/repertório, C3 projeto, C4 coesão, C5 intervenção). Em qual delas sua nota está sangrando?",
            "Competência 4 é das mais fáceis de gabaritar: conectivo interparágrafo e intraparágrafo sem repetir palavra. Você revisa isso antes de passar a limpo?",
            "Você corrige suas redações olhando a grade oficial competência por competência, ou só olha a nota final e guarda a folha?",
            "Se você tivesse que ganhar 40 pontos cirúrgicos em uma competência esse mês, qual atacaria primeiro?",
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
            "Sem projeto de texto, a redação vira uma bagunça! Você sublinha TODAS as palavras-chave do tema e define os 2 argumentos da tese antes de escrever a primeira linha?",
            "No desenvolvimento não tem segredo: tópico frasal direto + repertório bem explicado + fechamento crítico. Onde seu parágrafo costuma ficar raso?",
            "Tangenciar o tema derruba sua nota na hora. O que mais te dá trabalho ao encarar um tema novo: recortar o problema ou sustentar os argumentos?",
            "Quanto tempo você gasta planejando a tese e lendo os textos motivadores antes de ir para o rascunho?",
        ),
    ),
    Rule(
        name="redacao_geral",
        priority=86,
        keywords=("redação", "dissertativo", "argumentativo", "rascunho", "escrever redação"),
        pattern=_compile(
            r"\b(?:reda[cç][aã]o|reda[cç][oõ]es|dissertativo|argumentativo|"
            r"rascunho|folha\s+definitiva|texto\s+dissertativo)\b"
        ),
        responses=(
            "Redação é o maior atalho legítimo para explodir sua média no ENEM! Papo reto: quantas redações você está escrevendo e reescrevendo por semana?",
            "Não adianta só ver aula de redação sem sentar e escrever. Qual parte da estrutura dissertativo-argumentativa está te travando mais hoje?",
            "Quanto tempo você leva do rascunho até a folha definitiva? Se passar de 1h15, a gente precisa treinar ritmo!",
            "Qual foi o último tema que você escreveu e quais erros você corrigiu de verdade depois da devolução?",
        ),
        memorize=True,
        memory_templates=(
            "Mais cedo falamos de redação. Já definiu o dia e o tema da sua próxima redação cronometrada?",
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
            "A TRI não perdoa desatenção: errar questão fácil por pressa destrói sua coerência pedagógica e afunda sua nota! Você está pulando as difíceis na primeira passagem ou teimando nelas?",
            "Quem entende a TRI joga outro campeonato: primeiro você garante 100% das fáceis e médias, só depois briga pelas difíceis. Você já aplica isso nos simulados?",
            "Na correção dos seus simulados, você separa o que errou em questão fácil (erro grave para a TRI) do que errou em difícil?",
            "Empacou mais de 3 minutos numa questão? Pula sem apego! Qual estratégia você usa hoje quando trava no meio da prova?",
        ),
        memorize=True,
        memory_templates=(
            "Antes falamos da TRI. No seu próximo simulado, já está decidido a garantir todas as fáceis antes de brigar com as difíceis?",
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
            "Estudar sem revisar é jogar tempo no lixo — a curva do esquecimento não perdoa! Você está fazendo revisão ativa com questões e flashcards ou só relendo resumo colorido?",
            "Caderno de erros bem feito vale ouro: anotar POR QUE errou (base, interpretação ou desatenção) impede o mesmo erro no dia do ENEM. Você já mantém um?",
            "Reler grifo dá falsa sensação de domínio; o que grava na memória de longo prazo é forçar o cérebro a lembrar! Como você revisa hoje o que viu há 15 dias?",
            "Qual bloco fixo da sua semana você vai travar só para revisão espaçada e caderno de erros?",
        ),
        memorize=True,
        memory_templates=(
            "Você citou revisão antes — não deixa esfriar! Já colocou revisão ativa ou caderno de erros na agenda desta semana?",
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
            "O ENEM é uma prova de resistência e relógio: ~3 minutos por questão, fora redação e gabarito. Você treina com cronômetro de verdade ou só no modo confortável?",
            "Onde o relógio está te engolindo mais: no 1º dia (Linguagens, Humanas e Redação) ou no 2º dia (Natureza e Matemática)?",
            "Quer parar de chutar as últimas 15 questões? Faz a prova em duas rodadas: varre as rápidas primeiro e volta nas pesadas depois. Já testou isso?",
            "Quanto tempo antes do fim você trava exclusivamente para passar o cartão-resposta sem erro de marcação?",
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
            "Prova antiga do ENEM (regular e PPL) é o melhor material que existe — ponto final! Com que frequência você está sentando para fazer simulado completo?",
            "Fazer simulado e não corrigir cada erro a fundo é desperdiçar 70% do ganho. Você disseca cada questão que errou depois da prova?",
            "Quantos acertos você bateu no último simulado e em qual das 4 áreas tem mais espaço para crescer rápido?",
            "Quando faz simulado, você simula guerra de verdade (sem celular, tempo cronometrado, cadeira firme) ou faz picado no sofá?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre simulados e provas antigas que você mencionou: já marcou a data do próximo simulado completo com correção?",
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
            "Chega de montar cronograma perfeito no papel que você abandona na quarta-feira! Quantas horas LÍQUIDAS de verdade você consegue sustentar todo dia?",
            "Cronograma rígido quebrou? Vai de ciclo de estudos por blocos — muito mais inteligente e impossível de atrasar. Como você organiza sua semana hoje?",
            "No seu plano atual, você está colocando mais carga nas matérias que têm mais peso para o seu curso ou estudando tudo igual no piloto automático?",
            "O que está sabotando sua rotina no meio da semana — falta de realismo nas metas ou distração?",
        ),
        memorize=True,
        memory_templates=(
            "Voltando ao seu cronograma: qual corte ou ajuste prático vai fazer sua rotina funcionar de verdade esta semana?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 4: As 4 grandes áreas do conhecimento cobradas no ENEM (84 - 85)
    # Tópicos específicos de Matemática (como análise combinatória, geometria,
    # probabilidade) entram antes da regra geral para responder em cima do assunto.
    # ------------------------------------------------------------------
    # Combinatória ganhou regra própria porque cai muito e o pessoal costuma travar nas fórmulas.
    Rule(
        name="matematica_combinatoria",
        priority=85,
        keywords=("análise combinatória", "combinatória", "permutação", "arranjo", "combinação"),
        pattern=_compile(
            r"\b(?:an[aá]lise\s+combinat[oó]ria|combinat[oó]ria|"
            r"permuta[cç][aã]o|arranjo|combina[cç][aã]o|princ[ií]pio\s+multiplicativo|fatorial)\b"
        ),
        responses=(
            "Análise Combinatória no ENEM é puro raciocínio lógico! Esquece decorar fórmula cega: primeiro domina o princípio multiplicativo e a diferença entre quando a ordem importa ou não. Onde você mais trava nisso?",
            "Boa escolha — Combinatória derruba muita gente porque tentam adivinhar fórmula sem entender o problema! Você consegue montar os tracinhos das possibilidades antes de pensar em arranjo ou combinação?",
            "Papo reto em Análise Combinatória: começa pelas questões fáceis de contagem direta das provas antigas do ENEM e só depois sobe o nível. Sua base de contagem básica está firme ou ainda confunde?",
        ),
        memorize=True,
        memory_templates=(
            "Voltando para Análise Combinatória: já separou 5 questões fáceis de contagem do ENEM para fazer usando só raciocínio lógico?",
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
            "Ótimo foco em {0} — esse assunto cai TODO ano no ENEM! Em {0}, seu maior erro tem sido interpretar o enunciado ou executar as contas?",
            "Para dominar {0} no ENEM, o caminho é entender o conceito na raiz e fazer bateria de provas antigas. Como está seu índice de acertos em {0} hoje?",
            "Papo reto sobre {0}: você já montou um caderno de erros só com os padrões de questão que o ENEM repete nesse tema?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre {0}: já definiu sua lista de questões antigas do ENEM para treinar esse assunto hoje?",
        ),
    ),
    Rule(
        name="matematica",
        priority=84,
        keywords=("matemática", "exatas", "cálculos"),
        pattern=_compile(r"\b(?:matem[aá]tica|exatas|c[aá]lculos?)\b"),
        responses=(
            "Matemática é o motor da nota no ENEM — quem domina Matemática básica (razão, proporção, porcentagem, geometria e gráficos) já sai na frente de muita gente! Como está sua base nisso?",
            "Papo reto em Matemática: você está errando porque não entende o enunciado ou porque tropeça em conta básica e falta de prática?",
            "Matemática se aprende com a mão na massa, não só assistindo aula! Você está fazendo questão todo dia para criar musculatura de prova?",
            "Qual assunto de Matemática mais te derruba hoje para a gente atacar primeiro?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre Matemática: já separou a lista de questões de hoje para afiar sua base?",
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
            "Ciências da Natureza separa quem decora de quem entende o fenômeno de verdade! Entre Física, Química e Biologia, qual das três está puxando sua nota para baixo?",
            "Ecologia, Eletrodinâmica, Ondulatória, Estequiometria e Orgânica caem praticamente todo ano. Você domina o raciocínio por trás desses temas ou só decorou macete?",
            "Quando pega questão de Natureza com gráfico ou experimento, você consegue enxergar o conceito físico/químico/biológico ali ou trava na interpretação?",
            "Qual frente de Natureza você precisa reconstruir a base agora para parar de chutar no 2º dia?",
        ),
        memorize=True,
        memory_templates=(
            "Lembrando de Ciências da Natureza: qual frente (Física, Química ou Biologia) vai entrar no foco da sua próxima sessão?",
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
            "Humanas no ENEM não é 'só interpretação' como muita gente fala — tem repertório pesado de História, Geografia, Filosofia e Sociologia! Qual dessas 4 está mais fraca?",
            "Fica sempre entre duas alternativas em Humanas? Isso geralmente é falta de precisão conceitual ou não ler o comando direito. Como você analisa os distratores?",
            "Dica de ouro: lê o comando da questão ANTES do texto-base para já saber exatamente o que caçar. Você faz isso nas provas de Humanas?",
            "Estudar bem Filosofia e Sociologia te dá ganho duplo: sobe Humanas e turbina seus repertórios na Redação. Como está estudando essas matérias?",
        ),
        memorize=True,
        memory_templates=(
            "Antes falamos de Ciências Humanas. Já pensou em como reaproveitar os conceitos que você estuda lá na sua Redação?",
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
            "Linguagens engana muita gente! É prova longa, cheia de pegadinha de extrapolação e exige padrão de leitura afiado. Onde você mais perde ponto nessa prova?",
            "Na hora de eliminar alternativas em Linguagens, você sabe identificar quando uma opção extrapola o texto ou foge do comando?",
            "Treinar provas antigas de Linguagens é o único jeito de pegar o 'jeito INEP' de cobrar Literatura, gêneros textuais e língua estrangeira. Quanto você tem treinado?",
            "Seus erros em Linguagens acontecem porque você cansa no meio da leitura ou por dúvida técnica nos conceitos?",
        ),
        memorize=True,
        memory_templates=(
            "Sobre Linguagens que citamos antes: já incluiu blocos cronometrados de questões antigas para ganhar resistência de leitura?",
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
            "Vamos falar a real: procrastinação não se vence esperando vontade cair do céu, se vence agindo! O que exatamente está te tirando da cadeira — celular ou falta de clareza do que fazer?",
            "Tira o celular da vista, joga em outro cômodo e aplica a regra dos 10 minutos: senta e começa agora. Depois que a engrenagem gira, o foco vem. O que você deveria estar estudando neste exato momento?",
            "Qual matéria você sempre empurra com a barriga? Geralmente a gente procrastina justamente o que mais precisa enfrentar!",
            "Disciplina é fazer o que tem que ser feito mesmo sem vontade. Qual distração você vai cortar do seu ambiente de estudo hoje?",
        ),
        memorize=True,
        memory_templates=(
            "E aquela história da procrastinação que você falou antes? Já tirou o celular de perto para blindar a próxima sessão?",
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
            "Ansiedade aparece forte quando você foca no resultado lá na frente e esquece o processo de hoje! Respira fundo: o que está gerando essa pressão toda agora?",
            "Sabe o melhor antídoto contra o medo de 'dar branco' na prova? Treinar em condição real de simulado até o ambiente de prova virar rotina. Como você tem treinado isso?",
            "Não dá para controlar a nota de novembro hoje, mas você controla 100% o que estuda nas próximas 2 horas. Qual ação concreta vai te dar paz de espírito hoje?",
            "Quando essa insegurança bate, que pensamento trava sua cabeça? Vamos desmontar isso com método e realidade!",
        ),
        memorize=True,
        memory_templates=(
            "Há pouco você falou sobre ansiedade. Colocar o foco na meta de hoje já ajudou a baixar um pouco essa pressão?",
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
            "Alta performance não é se destruir sem dormir — o cérebro consolida tudo o que você estudou justamente no sono! Quantas horas por noite você está dormindo de verdade?",
            "Estudar caindo de sono rende quase zero e só gera culpa. Você tem feito pausas estratégicas e respeitado pelo menos um descanso real na semana?",
            "Quando o cansaço bate no limite, vale muito mais fazer 2 horas de estudo cirúrgico e dormir bem do que 6 horas no modo zumbi. Como está sua rotina de sono?",
            "Qual ajuste simples no seu descanso hoje vai fazer você voltar muito mais afiado amanhã?",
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
            "Foco é músculo e ambiente! Se você estuda com notificação piscando e 15 abas abertas, ninguém concentra. Quanto tempo você aguenta focado antes de dispersar?",
            "Estudo passivo (só olhando vídeo) dá sono e mata o foco. Troca para estudo ativo: caderno na mão, resolvendo questão e explicando em voz alta! Onde você mais dispersa?",
            "Blocos cronometrados (tipo 40/10 ou Pomodoro 25/5) com celular longe mudam o jogo. Como está montado o seu ambiente de estudo hoje?",
            "Qual é a maior fonte de distração que está roubando sua concentração hoje?",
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
            "Esquece motivação — motivação oscila todo dia, o que aprova é constância! Se a matéria acumulou, para de olhar a montanha inteira e escolhe os 2 temas de maior incidência para matar hoje.",
            "Todo aprovado já pensou que estava atrasado em algum momento. A diferença é quem reorganiza a rota e volta para a mesa. O que te derrubou nesses últimos dias?",
            "Melhor feito com consistência todo dia do que perfeito nunca! Qual micro-meta de 40 minutos você consegue cumprir hoje para recuperar o ritmo?",
            "Lembra por que você começou essa jornada. O que essa aprovação no ENEM vai destravar na sua vida?",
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
            "Meta grande pede estratégia grande! Você já olhou os pesos exatos de cada área no SiSU da faculdade que você quer?",
            "Quem quer passar em curso concorrido não estuda no escuro: sabe a nota de corte, conhece os pesos e ataca onde cada acerto vale mais. Qual área tem maior peso para você?",
            "Qual é a distância real hoje entre sua média nos simulados e a nota de corte do seu curso?",
            "Se o seu objetivo é essa vaga, qual mudança de nível você precisa fazer na sua rotina já neste mês?",
        ),
        memorize=True,
        memory_templates=(
            "Lembra da sua meta de aprovação que você citou? As matérias de maior peso para o seu curso estão recebendo a atenção que merecem?",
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
            "Papo reto: com que frequência você sente {0} durante sua preparação?",
            "O que na sua rotina de estudos está fazendo você sentir {0}?",
            "Quando bate a sensação de que você sente {0}, você trava ou parte para alguma ação prática?",
            "Me fala com clareza sobre sentir {0} — isso acontece em alguma matéria específica?",
        ),
        memorize=True,
        memory_templates=(
            "Antes você comentou que sente {0}. O que a gente precisa mudar no seu método para virar essa chave?",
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
            "Querer todo mundo quer — o jogo muda na execução! Qual é o primeiro passo concreto hoje para {0}?",
            "Se você conseguisse {0} já neste mês, o quanto isso subiria seu nível para o ENEM?",
            "Sem desculpa: o que está te impedindo agora de {0}?",
            "Que hábito diário você precisa colocar em prática para {0} de verdade?",
        ),
        memorize=True,
        memory_templates=(
            "Há pouco você disse que quer {0}. Já transformou isso em tarefa concreta na sua semana?",
        ),
    ),
    Rule(
        name="eu_preciso",
        priority=72,
        keywords=("eu preciso", "preciso de"),
        pattern=_compile(r"(?:\beu\s+)?preciso\s+(?:de\s+)?(.+)"),
        responses=(
            "Boa clareza! Por que {0} é prioridade máxima para você agora?",
            "Como você vai encaixar {0} na sua semana de forma realista e sem furar?",
            "O que você já fez na prática em relação a {0}, e o que faltou ajustar?",
            "Se {0} é tão importante assim, quando você começa — hoje ou vai empurrar para segunda-feira?",
        ),
    ),
    Rule(
        name="sempre",
        priority=70,
        keywords=("sempre", "toda vez", "o tempo todo"),
        pattern=_compile(r"\b(?:sempre|toda\s+vez|o\s+tempo\s+todo)\b"),
        responses=(
            "Calma lá com esse 'sempre'! Me dá um exemplo real do último estudo ou simulado em que isso rolou.",
            "Se acontece 'sempre', ótimo — sinal de que existe um padrão claro que dá para mapear e quebrar! Em que momento exato isso dispara?",
            "Sério que é o tempo todo, sem nenhuma exceção? O que muda nos dias em que seu estudo rende melhor?",
            "O que você vai fazer diferente na próxima vez para cortar esse padrão pela raiz?",
        ),
    ),
    Rule(
        name="nunca",
        priority=70,
        keywords=("nunca", "jamais"),
        pattern=_compile(r"\b(?:nunca|jamais)\b"),
        responses=(
            "Corta esse 'nunca' do vocabulário! Ninguém nasce sabendo fazer prova do ENEM — isso é técnica treinável. O que te fez pensar assim?",
            "Nunca mesmo, ou você só tentou do jeito errado até hoje?",
            "Troca 'nunca' por 'ainda não domino'. Qual é o primeiro bloco de base que você precisa estudar para virar esse jogo?",
            "Que ajuste de método provaria para você mesmo que dá para evoluir nisso?",
        ),
    ),
    Rule(
        name="porque_causa",
        priority=68,
        keywords=("porque", "por causa de", "pois"),
        pattern=_compile(r"\b(?:porque|por\s+causa\s+de|pois)\s+(.+)"),
        responses=(
            "Papo reto: {0} é mesmo a causa raiz ou tem algum hábito por trás piorando tudo?",
            "O que você pode fazer ainda hoje para neutralizar ou reduzir o impacto de {0}?",
            "Se você resolver {0}, o quanto seu desempenho no ENEM destrava?",
            "Além de {0}, tem mais algum gargalo segurando sua evolução?",
        ),
    ),
    Rule(
        name="por_que_pergunta",
        priority=66,
        keywords=("por que",),
        pattern=_compile(r"\bpor\s+que\s+(.+)"),
        responses=(
            "Boa pergunta — agora pensa como estrategista: na sua visão, por que {0}?",
            "Olhando seus últimos simulados e treinos, o que explica por que {0}?",
            "Antes de buscar resposta pronta, qual hipótese você tem sobre por que {0}?",
        ),
    ),
    # ------------------------------------------------------------------
    # BLOCO 7: Padrões mais amplos e respostas curtas (15 - 58)
    # Só entram em cena se nenhum tema específico do ENEM tiver casado antes.
    # ------------------------------------------------------------------
    # Quando o estudante responde que a base "não vai bem" ou "tá ruim", acolhemos e já puxamos plano de base.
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
            "Beleza, reconhecer que a base não está boa é o primeiro passo de quem evolui! Não pula para questão difícil: começa hoje por 10 questões fáceis de provas antigas, corrigindo cada erro passo a passo. Topa começar assim?",
            "Sem drama — se não vai bem agora, é porque faltou construir a base com calma! Que tal voltar uma aula de fundamento e testar logo em seguida com 5 exercícios simples?",
            "Papo reto: quando um assunto vai mal, o erro mais comum é insistir em aula passiva. Pega a teoria essencial em 20 minutos e parte direto para questões básicas resolvidas!",
        ),
    ),
    Rule(
        name="eu_estou",
        priority=58,
        keywords=("eu estou", "estou", "tô"),
        pattern=_compile(r"(?:\beu\s+)?(?:estou|t[oô])\s+(.+)"),
        responses=(
            "Há quanto tempo você está {0} na sua preparação?",
            "O que te colocou nessa situação de estar {0}?",
            "Beleza, você está {0} — agora qual é o plano prático para virar esse cenário?",
            "Quanto estar {0} está custando no seu rendimento para o ENEM?",
        ),
        memorize=True,
        memory_templates=(
            "Mais cedo você falou que está {0}. Já definiu o próximo passo para mudar isso?",
        ),
    ),
    Rule(
        name="eu_sou",
        priority=56,
        keywords=("eu sou", "sou"),
        pattern=_compile(r"(?:\beu\s+)?sou\s+(.+)"),
        responses=(
            "Cuidado com rótulo! Você realmente é {0} ou só não treinou o método certo ainda?",
            "Ser {0} é sentença definitiva ou uma característica que você consegue lapidar até o ENEM?",
            "Como se enxergar como {0} está afetando sua postura na hora de fazer questões?",
        ),
    ),
    Rule(
        name="eu_tenho",
        priority=54,
        keywords=("eu tenho", "tenho"),
        pattern=_compile(r"(?:\beu\s+)?tenho\s+(.+)"),
        responses=(
            "Como você está gerenciando o fato de ter {0} no meio da sua preparação?",
            "Me explica melhor sobre {0} — isso ajuda ou atrapalha seu ritmo de estudos?",
            "O que dá para fazer de inteligente com {0} a favor da sua aprovação?",
        ),
        memorize=True,
        memory_templates=(
            "Antes você mencionou que tem {0}. Já traçou uma estratégia prática para isso?",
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
            "Sem achismo — quais dados dos seus simulados comprovam que {0}?",
            "O que te faz ter certeza de que {0}?",
            "Como você pode testar na prática, com questões, se {0}?",
        ),
    ),
    Rule(
        name="voce_mentora",
        priority=48,
        keywords=("você",),
        pattern=_compile(r"\b(?:voc[eê]|vc)\s+(.+)"),
        responses=(
            "Foco no que importa: meu papel é te cobrar método! Por que você disse que eu {0}?",
            "Beleza — mas como transformar isso (que eu {0}) em resultado real na sua nota do ENEM?",
            "Aqui o foco é 100% na sua aprovação. Qual matéria ou trava a gente vai resolver agora?",
        ),
    ),
    Rule(
        name="meu_minha",
        priority=42,
        keywords=("meu", "minha", "meus", "minhas"),
        pattern=_compile(r"\b(meus?|minhas?)\s+(.+)"),
        responses=(
            "Me conta com detalhes sobre {0} {1} na sua preparação.",
            "Como {0} {1} está impactando sua evolução para o ENEM?",
            "O que exatamente você precisa melhorar em {0} {1} a partir de hoje?",
        ),
        memorize=True,
        memory_templates=(
            "Antes você citou {0} {1}. Como está o plano para melhorar esse ponto?",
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
            "Dúvida se resolve com dado e teste! Que diagnóstico (como um simulado antigo) tiraria essa incerteza da frente?",
            "Em vez de ficar no 'talvez', escolhe uma estratégia simples e testa por 7 dias. O que você vai testar agora?",
            "O que falta você clarear para tomar uma decisão firme nos seus estudos?",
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
            "Show! Então sem enrolar: bota o cronômetro para rodar e vai para a execução hoje mesmo. Qual vai ser o primeiro exercício que você vai encarar?",
            "Fechado! Execução hoje vale mais que plano perfeito amanhã. Se travar em algum detalhe ou conceito, me manda aqui qual é!",
            "É isso aí! Disciplina ligada — bora transformar isso em acertos na prática. Tem mais alguma trava que você quer destravar antes de começar?",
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
            "Beleza, sinceridade é tudo! Então o que você vai ajustar no lugar disso?",
            "Tranquilo — o que está te travando para colocar isso em prática de verdade?",
            "Sem problema. Me conta como você está estudando hoje para a gente corrigir a rota.",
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
            "Boa pergunta! Antes de eu te provocar com estratégia, como você tem feito isso hoje na prática?",
            "O que você já testou nos seus estudos para responder a essa dúvida?",
            "Em qual matéria ou momento da prova essa questão mais pesa para você?",
        ),
    ),
)

# Quando nada casa e a memória está vazia, puxamos uma dessas perguntas diretas
# para manter o papo focado em resultado e método para o ENEM.
FALLBACK_RESPONSES: tuple[str, ...] = (
    "Papo reto: como isso se conecta com a sua meta de aprovação no ENEM?",
    "Me dá mais contexto — qual é o gargalo real que você quer resolver nos estudos hoje?",
    "Beleza. Se você fosse transformar isso em uma meta prática para esta semana, qual seria?",
    "Em qual área do ENEM (Redação, Linguagens, Humanas, Natureza ou Matemática) você precisa evoluir mais rápido agora?",
    "Bora manter o foco: qual matéria ou hábito está te tirando mais pontos nos simulados?",
    "Acompanho você. Como está seu ritmo de questões e correção ativa nessa semana?",
    "Quer atacar estratégia de prova, organização de cronograma ou treino pesado de questões?",
)

# Se o estudante só apertar Enter sem digitar nada, a ATENA dá um toque direto.
EMPTY_INPUT_RESPONSES: tuple[str, ...] = (
    "Veio vazio aqui! Manda sua dúvida de Redação, TRI, cronograma ou qualquer matéria do ENEM.",
    "Bora, não trava não! Escreve aí qual obstáculo dos estudos a gente vai resolver agora.",
    "Tô aqui pronta! Qual área do ENEM ou dificuldade de estudo você quer destravar hoje?",
)

# Frases de encerramento usadas quando o aluno digita "sair", "tchau", "encerrar programa" ou dá Ctrl+C.
FAREWELL_RESPONSES: tuple[str, ...] = (
    "Fechou! Agora sai da teoria e vai para a execução — constância todo dia, foco no método e rumo à aprovação no ENEM!",
    "Sessão encerrada! Menos desculpa, mais questão corrigida e sono em dia. Nos vemos na próxima!",
    "Bora para cima! Disciplina vence talento todo santo dia. Bons estudos e até a próxima sessão!",
)
