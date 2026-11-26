# ELIZA ENEM — Mentora e Orientadora de Estudos em Python

Aplicação de linha de comando (CLI) em Python puro inspirada no chatbot clássico **ELIZA**, de **Joseph Weizenbaum** (MIT, 1966), adaptada para atuar como uma **Mentora e Orientadora de Estudos focada no ENEM (Exame Nacional do Ensino Médio)**.

O projeto aplica **reconhecimento de padrões com expressões regulares**, **prioridade de palavras-chave**, **reflexão/inversão de pronomes e verbos em passada única**, **memória conversacional** e **heurísticas de orientação de estudos** — utilizando exclusivamente a **biblioteca padrão do Python**, sem dependências externas.

---

## Cobertura Temática para o ENEM

O conjunto de regras (`src/rules.py`) reúne **38+ padrões priorizados** cobrindo toda a jornada do vestibulando:

- **Redação:** estrutura dissertativo-argumentativa, projeto de texto, tese, tema/tangenciamento, repertório sociocultural, as 5 competências e proposta de intervenção (5 elementos).
- **Áreas do Conhecimento:** Linguagens, Ciências Humanas, Ciências da Natureza e Matemática e suas Tecnologias.
- **Rotina e Estratégia:** cronograma e ciclo de estudos, simulados e provas antigas, TRI (Teoria de Resposta ao Item), revisão espaçada/caderno de erros, gestão de tempo no dia da prova e metas do SiSU/ProUni.
- **Dificuldades e Bloqueios:** procrastinação, cansaço/sono, ansiedade pré-prova, falta de foco, desmotivação e bloqueios específicos capturados com reflexão de pronomes.

---

## Arquitetura do Projeto

```text
.
├── main.py                  # Ponto de entrada da CLI (configuração UTF-8 e inicialização)
├── src/
│   ├── __init__.py          # Exporta as classes principais do pacote
│   ├── text_processor.py    # Normalização de texto (com acentos) e reflexão em passada única
│   ├── rules.py             # 38+ regras regex focadas no ENEM com pesos de prioridade e fallbacks
│   └── eliza.py             # Motor de conversação (pipeline, memória, anti-repetição e loop CLI)
├── tests/
│   ├── __init__.py
│   └── test_eliza.py        # Suíte automatizada com unittest (processamento, regras ENEM e CLI)
└── README.md                # Documentação geral e guia técnico para apresentação
```

### Responsabilidade de Cada Módulo

- **[main.py](main.py)**: configura o fluxo UTF-8 no terminal (garantindo acentuação correta inclusive no Windows PowerShell/CMD), instancia o motor e inicia a sessão de mentoria.
- **[src/text_processor.py](src/text_processor.py)**: centraliza a normalização Unicode (`NFC`), limpeza de pontuação preservando acentos do português (`á, é, í, ó, ú, â, ê, ô, ã, õ, ç`) e hífens internos (`sinto-me`, `texto-base`), além da função `reflect()` para inversão segura de pronomes e verbos.
- **[src/rules.py](src/rules.py)**: define a estrutura imutável `Rule` e os padrões priorizados de mentoria do ENEM, além de respostas de *fallback*, entrada vazia e despedida contextualizadas ao vestibular.
- **[src/eliza.py](src/eliza.py)**: implementa a classe `Eliza` (ordenação por prioridade, casamento de padrões, memória conversacional, prevenção de repetição consecutiva) e a função `run_chat()` (loop ativo de terminal com tratamento gracioso de entradas vazias, comandos de saída, `Ctrl+C` e `EOFError`).
- **[tests/test_eliza.py](tests/test_eliza.py)**: valida cada camada do sistema de forma automatizada com `unittest`.

---

## Como Executar

### Requisitos
- **Python 3.10+** (nenhuma biblioteca externa é necessária).

### Iniciar a mentoria no terminal

```bash
python main.py
```

Durante a conversa, digite livremente suas dúvidas ou dificuldades de estudo em português e pressione `Enter`. Para encerrar a sessão, digite `sair`, `tchau`, `exit`, `quit` (ou pressione `Ctrl+C`).

### Executar os testes automatizados

```bash
python -m unittest discover -s tests -v
```

---

## Exemplo de Diálogo

```text
======================================================================
  ELIZA ENEM — Mentora e Orientadora de Estudos (Estilo Weizenbaum)
  Converse sobre Redação, áreas do ENEM, TRI, simulados, cronograma
  ou bloqueios de estudo. Usa regex, prioridade e reflexão de pronomes.
  Comandos para encerrar: sair | tchau | exit | quit | Ctrl+C
======================================================================

ELIZA ENEM > Olá! Eu sou a ELIZA ENEM, sua mentora de estudos. Qual é o seu maior foco ou desafio na preparação para o ENEM hoje?

Estudante  > Olá!
ELIZA ENEM > Olá! Que bom ver você por aqui. Qual é a sua meta ou maior dúvida nos estudos para o ENEM hoje?

Estudante  > Eu não consigo fazer a conclusão da minha redação.
ELIZA ENEM > Por que você acha que não consegue fazer a conclusão da sua redação?

Estudante  > Fico inseguro sobre os 5 elementos da proposta de intervenção.
ELIZA ENEM > Na Competência 5, a proposta de intervenção precisa dos 5 elementos: agente, ação, meio/modo, efeito e detalhamento. Qual deles você costuma esquecer na conclusão?

Estudante  > Também estou errando questões fáceis de Matemática por causa da TRI.
ELIZA ENEM > A TRI (Teoria de Resposta ao Item) valoriza muito a coerência pedagógica: acertar as questões fáceis e médias protege sua nota! Você costuma pular questões muito longas ou difíceis na primeira leitura?

Estudante  > Estou procrastinando muito com o celular quando vou montar meu cronograma.
ELIZA ENEM > A procrastinação geralmente aparece quando a tarefa parece grande ou desconfortável demais. O que você costuma fazer quando evita começar a estudar?

Estudante  > Hoje choveu o dia inteiro aqui.
ELIZA ENEM > Há pouco você comentou que não consegue fazer a conclusão da sua redação. Já pensou em uma estratégia específica para destravar isso nesta semana?

Estudante  > tchau
ELIZA ENEM > Ótima conversa! Bons estudos, mantenha a constância e conte comigo sempre que precisar ajustar sua rota para o ENEM!
```

---

## Funcionamento Técnico Interno (Guia para Apresentação)

O motor de conversação segue um pipeline determinístico de 5 etapas inspirado no algoritmo *SCRIPT* original de Weizenbaum:

```mermaid
flowchart LR
    A["1. Entrada Bruta"] --> B["2. Normalização\n(NFC, minúsculas,\nlimpeza mantendo acentos)"]
    B --> C["3. Busca por Prioridade\n(Regras ENEM ordenadas\npor peso decrescente)"]
    C -->|Regra casou| D["4. Captura + Reflexão\n(Passada única:\neu <-> você, meu <-> seu)"]
    D --> E["5. Montagem da Resposta\n(Anti-repetição +\nMemória de tópicos)"]
    C -->|Nenhuma regra| F["Memória ou Fallback\n(Retoma tópico anterior\nou pergunta do vestibular)"]
```

### 1. Normalização de Texto (`normalize_text`)
1. Aplica `unicodedata.normalize("NFC", text)` para padronizar caracteres acentuados.
2. Converte tudo para minúsculas (`str.lower()`).
3. Remove pontuação (`.`, `,`, `!`, `?`, `;`, `:`, etc.) mantendo letras acentuadas do português (`\w` Unicode) e hífens internos (`texto-base`, `sinto-me`).
4. Colapsa espaços extras em um único espaço.

### 2. Busca por Prioridade de Palavras-Chave (*SCRIPT*)
Na inicialização, a classe `Eliza` ordena todas as regras em ordem decrescente de `priority` (de `98` até `15`).
- Se o estudante escrever **"Estou com dúvida na proposta de intervenção da minha redação"**, existem termos de múltiplas regras (`redacao_intervencao` = 90, `redacao_geral` = 86, `eu_estou` = 58, `meu_minha` = 42).
- Como o motor avalia por prioridade decrescente, `redacao_intervencao` (peso `90`) vence automaticamente, oferecendo uma orientação direcionada à Competência 5 em vez de uma resposta genérica.

### 3. Captura de Padrão com Expressões Regulares (`re`)
Regras com grupos de captura (`(.+)`) isolam exatamente a dificuldade ou objetivo expresso pelo estudante:
- Entrada normalizada: `"eu não consigo fazer a conclusão da minha redação"`
- Regra `nao_consigo`: `(?:\beu\s+)?n[aã]o\s+(?:consigo|posso|sei\s+como)\s+(.+)`
- Grupo capturado `{0}`: `"fazer a conclusão da minha redação"`

### 4. Reflexão / Inversão de Pronomes e Verbos em Passada Única (`reflect`)
O trecho capturado passa pela função `reflect()`, que inverte pronomes e verbos da 1ª para a 2ª/3ª pessoa e vice-versa (`eu <-> você`, `meu/minha <-> seu/sua`, `me <-> te`, `estou <-> está`, `sou <-> é`, `consigo <-> consegue`, `estudo <-> estuda`, etc.).

**Por que a passada única é essencial?**
Substituições sequenciais com `.replace()` causariam sobrescrita encadeada (`"eu"` → `"você"` → `"eu"`). Por isso, `src/text_processor.py` compila **uma única regex** com delimitadores Unicode `(?<!\w)...(?!\w)` e aplica `re.sub` em passada única da esquerda para a direita:
- Entrada: `"fazer a conclusão da minha redação"` → Reflexão: `"fazer a conclusão da sua redação"`
- Resposta montada: `"Por que você acha que não consegue fazer a conclusão da sua redação?"`

### 5. Montagem da Resposta, Anti-Repetição e Memória Conversacional
- **Anti-repetição**: `_choose_non_repeating()` evita repetir consecutivamente o mesmo template da regra.
- **Memória de sessão (`deque`)**: regras com `memorize=True` guardam perguntas de acompanhamento sobre o que o estudante mencionou (ex.: TRI, redação, cronograma, procrastinação). Quando uma fala não casa com nenhuma regra, a mentora retoma o tópico memorizado; se a memória estiver vazia, utiliza um *fallback* contextualizado ao ENEM.
