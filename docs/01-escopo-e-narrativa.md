# Etapa 1 — Escopo e Narrativa

> Documento de trabalho da Etapa 1 do roteiro (seção 13 do enunciado).
> Base para a seção 2 do relatório técnico ("História, fases, regras e condições de vitória").

## 1. Decisões de projeto

| Item | Decisão | Justificativa |
|---|---|---|
| Linguagem | Python | Simples de executar pela avaliadora; testes com `pytest`. |
| Interface | Web com FastHTML (+ HTMX) | Interface clara sem build de front-end; tudo em Python. |
| Arquitetura | `core/` e `game/` independentes de `web/` | Exigência de separação entre regras, estruturas, algoritmos e interface (seção 12). Permite testar sem servidor e reaproveitar o núcleo no solver. |
| Hospedagem | A definir | GitHub Pages descartado (não executa Python no servidor). O jogo deve sempre rodar localmente. |
| Trabalho | Individual, desenvolvimento incremental por fase | — |

## 2. Narrativa

### 2.1. Tom

Mistério leve e investigativo, sem humor sobre eleições e sem qualquer alusão política.
Os textos são claros e didáticos: a narrativa deve **ensinar as regras** do jogo, para que
alguém que nunca o viu consiga jogar sem explicação oral (Etapa 12 do roteiro).

### 2.2. Cenário

Verídia é uma cidade **inteiramente fictícia**. No ano de 2042, ao final da apuração de sua
eleição municipal, uma falha de sincronização atingiu o sistema de auditoria. Nenhum registro
foi necessariamente alterado, mas os dados ficaram fora de ordem, conexões entre locais foram
interrompidas e parte da trilha de processamento não pode ser consultada diretamente.

A **Comissão Independente de Verificação (CIV)**, entidade apartidária, pede ajuda para
responder a uma única pergunta:

> É possível reconstruir uma trilha coerente entre os registros de origem, os locais de
> votação e o relatório final, respeitando todas as regras do cenário?

O objetivo **não é favorecer opção alguma**, e sim verificar a consistência dos dados.

### 2.3. Personagens

| Personagem | Papel |
|---|---|
| **Analista de Integridade de Dados** | O jogador. Informa um codinome no início da partida. Missão: recuperar cinco selos de auditoria e chegar ao Cofre de Verificação. |
| **ÍRIS** — Índice de Rastreamento e Integridade de Sufrágios | IA fictícia da CIV. Narra cada fase, apresenta os objetivos, dá dicas e **explica por que uma jogada foi recusada**. |
| **A Falha de Sincronização** | O "antagonista". Não é uma pessoa: é um evento técnico que embaralhou registros e fragmentou conexões. Ninguém é culpado — o jogo permanece apartidário. |

### 2.4. Opções de votação (fictícias)

- Representadas por **números inteiros de 1 a 5**, exibidos sem formatação.
- Não há voto em branco nem nulo. O enunciado não define a quantidade de opções; cinco dão
  variedade aos registros (inclusive valores repetidos, úteis nos testes de ordenação) sem
  tornar o relatório final difícil de acompanhar.
- Números de um dígito não coincidem com números de candidatos ou partidos reais
  (partidos usam 2 dígitos; senadores, 3).
- Não há nomes, imagens, slogans ou partidos associados às opções.
- **Onde aparecem**: na lista de registros (Fase 1 e passo 2 da Fase 5), como critério opcional
  de ordenação e no relatório de consistência da Fase 5 (totais por opção).
- **Nomes na interface (possível evolução)**: nomes fictícios podem ser associados aos números
  apenas para exibição, por um mapeamento separado (ex.: `1 → "nome fictício"`). O registro
  continua guardando só o número; regras, ordenação e testes não mudam. Os nomes devem continuar
  sem relação com pessoas, partidos ou slogans reais.

### 2.5. Campos do registro de votação (resumo)

| Campo | Tipo | Observação |
|---|---|---|
| `id_registro` | texto | Ex.: `VR-0081`. Único; não pode se repetir. |
| `zona` | inteiro | Código da zona. |
| `secao` | inteiro | Código da seção. |
| `opcao` | inteiro (1–5) | Opção fictícia. Valor fora do conjunto válido → registro `DIVERGENTE`. |
| `timestamp` | horário | Horário de processamento no cenário. |
| `status` | `PENDENTE` \| `CONFERIDO` \| `DIVERGENTE` | Situação do registro. |

O detalhamento (validações, campos extras) será feito na Etapa 3 — Desenhar os dados.

## 3. Falas da ÍRIS

### 3.1. Abertura do jogo

> Olá, Analista. Eu sou a ÍRIS, sistema de apoio da Comissão Independente de Verificação.
>
> Esta noite, durante a apuração da eleição municipal de Verídia, uma **falha de sincronização**
> atingiu nosso sistema de auditoria. Não temos indícios de que algum registro tenha sido
> alterado — mas os dados chegaram fora de ordem, algumas conexões entre os locais de votação
> caíram e parte da trilha de processamento ficou inacessível.
>
> Sua missão é recuperar os **cinco selos de auditoria**. Cada selo prova que uma etapa da trilha
> foi reconstruída seguindo regras claras. Com os cinco selos, o **Cofre de Verificação** se abre
> e poderemos dizer, com segurança, se a apuração simulada é consistente.
>
> Lembre-se: não estamos aqui para favorecer nenhuma opção. Nosso único compromisso é com os dados.

### 3.2. Aberturas das fases

As mensagens abaixo seguem o enunciado, adaptadas para a voz da ÍRIS.

**Fase 1 — O Arquivo Embaralhado**
> Alerta: o arquivo de registros chegou fora de ordem. A sequência original foi perdida.
> Antes de investigar, precisamos organizar os dados **sem perder nenhum registro**.

**Fase 2 — A Central de Triagem**
> Os registros foram organizados. Agora precisamos movimentar as evidências sem quebrar a
> sequência de processamento. Atenção: algumas ações podem ser desfeitas; outras obedecem
> à ordem de chegada.

**Fase 3 — O Mapa das Seções**
> As evidências estão organizadas, mas a trilha entre os locais foi fragmentada. Há caminhos
> alternativos, conexões interrompidas e passagens que dependem de pistas já coletadas.
> Reconstrua a rota sem se perder no mapa.

**Fase 4 — O Cofre dos Estados**
> O sistema está explorando caminhos repetidos. Para não investigar a mesma configuração
> indefinidamente, precisamos reconhecer estados já visitados. O cofre só abre quando a
> memória do sistema estiver organizada.

**Fase 5 — A Auditoria Final**
> Todos os selos foram recuperados. Agora é preciso reconstruir a trilha completa, conferir as
> evidências e demonstrar que o resultado decorre das regras — e não de uma resposta
> pré-programada.

## 4. Objetivos e selos das fases

| Fase | Objetivo verificável | Selo |
|---|---|---|
| 1 | Lote ordenado por zona → seção → horário, sem registros perdidos ou duplicados | Selo da Ordem |
| 2 | Lista de custódia exatamente E2 → E4 → E1 → E6, usando fila, pilha e lista ligada | Selo da Custódia |
| 3 | Chegar ao Centro de Validação após passar pela autenticação, com as pistas exigidas e sem esgotar a energia | Selo da Rota |
| 4 | Distinguir estados aparentemente iguais e indexar os visitados em uma AVL, sem expandir repetidos | Selo da Memória |
| 5 | Solver encontra/valida a trilha completa e gera o relatório de consistência | Selo da Verificação (abre o Cofre) |

### 4.1. Dinâmica geral da Fase 5 (a detalhar na Etapa 2)

Pipeline encadeado, em que o resultado de cada passo alimenta o próximo:

1. **Seleção do lote** de registros (reproduzível por seed).
2. **Organização** (mecânica da Fase 1): ordenação por chave composta; registros problemáticos
   são marcados como `DIVERGENTE` e viram as evidências do passo seguinte.
3. **Triagem** (mecânica da Fase 2): as evidências formam a lista de custódia segundo uma regra
   derivada dos dados, não uma sequência fixa.
4. **Mapa** (mecânica da Fase 3): as evidências processadas liberam portas; o jogador navega até
   o Centro de Validação.
5. **Solver**: valida o caminho do jogador e encontra a própria solução com BFS e DFS, exibindo
   métricas e árvore de busca.
6. **Relatório de consistência** (com resultados ordenados) e abertura do Cofre de Verificação.

## 5. Regras gerais do jogo

| Regra | Decisão | Base no enunciado |
|---|---|---|
| Progressão | Fases liberadas em sequência (campanha), **sem volta**: ao avançar, a fase anterior fica concluída e não pode ser reaberta. Uma barra de progresso mostra os selos conquistados. | — |
| Solver | Opção própria no menu principal ("Resolver"), separada da campanha: a ÍRIS joga a partida inteira por busca, com os mesmos dados e as mesmas regras do modo manual, sem escolhas humanas. | RF01; Etapa 11 |
| Reinício | Botão "Reiniciar fase" disponível apenas na fase atual: zera a fase e **remove o selo dela**, se já conquistado (o jogador precisa resolvê-la de novo para avançar). Sem efeito cascata, pois fases anteriores não podem ser reabertas. "Reiniciar jogo", pelo menu, volta à Fase 1 sem selos. | Seção 3 |
| Desfazer | Somente nas **Fases 2 e 3**, usando a pilha de histórico. Cada fase desfaz apenas suas próprias ações. Fases 1, 4 e 5 não têm desfazer, para não aumentar a complexidade. | Seção 3 ("pelo menos um tipo de ação") |
| Seed | Fixa (42) dentro do jogo e não exibida ao jogador, que não teria uso para ela; garante dados reproduzíveis nos testes, nas métricas e no relatório. | Seção 3; RF03 |
| Energia | **Créditos de acesso**, com **custo fixo de 1 crédito** por travessia de canal. Só atravessar uma conexão consome créditos (coletar pista ou liberar porta não). Movimento sem créditos suficientes é recusado. Existe apenas no mapa (Fase 3 e passo 4 da Fase 5). | Seções 7.3, 7.4, 9.1 e 15 ("energia insuficiente"); 7.4 permite custo unitário |

### 5.1. Leitura do mapa

O mapa é a **rede de auditoria de Verídia** (leitura digital):

- **Vértices**: sistemas/servidores (Central de Auditoria, Arquivo Norte, Centro de Validação…).
- **Arestas**: canais de rede entre eles.
- **Portas**: acessos bloqueados que exigem uma credencial (pista coletada).
- **Conexões interrompidas**: canais derrubados pela Falha de Sincronização.

Com custo fixo, o custo de um caminho é igual ao seu número de arestas; por isso, a BFS encontra
o caminho válido de menor custo. O relatório deve deixar claro que isso vale **porque o custo é
uniforme**, e não valeria em um grafo ponderado (seção 7.2 do enunciado). As arestas guardarão o
custo como atributo (valor 1), para permitir custo variável no futuro sem reestruturar o grafo.

## 6. Pendências da Etapa 1

- [x] Aprovar objetivos e nomes dos selos (seção 4).
- [x] Regras gerais: progressão, solver, reinício, desfazer, seed e energia (seção 5).
- [x] Recorte de escopo: **sem bônus**. O foco é cumprir integralmente os requisitos obrigatórios
  (checklist da seção 19 do enunciado). Itens como níveis de dificuldade, geração procedural e
  visualização animada ficam fora do escopo. *Revisto em 07/12/2026, depois dos requisitos
  obrigatórios: entrou a visualização animada das estruturas (bônus da seção 18), dentro das
  próprias fases; ver `04-interface.md`. Depois, também a heurística A\* com fila de
  prioridade e o editor de mapas, este fora da campanha.*
