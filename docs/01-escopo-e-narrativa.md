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

## 4. Objetivos e selos das fases — *em discussão*

| Fase | Objetivo verificável | Selo (proposta) |
|---|---|---|
| 1 | Lote ordenado por zona → seção → horário, sem registros perdidos ou duplicados | Selo da Ordem |
| 2 | Lista de custódia exatamente E2 → E4 → E1 → E6, usando fila, pilha e lista ligada | Selo da Custódia |
| 3 | Chegar ao Centro de Validação após passar pela autenticação, com as pistas exigidas e sem esgotar a energia | Selo da Rota |
| 4 | Distinguir estados aparentemente iguais e indexar os visitados em uma AVL, sem expandir repetidos | Selo da Memória |
| 5 | Solver encontra/valida a trilha completa e gera o relatório de consistência | Selo da Verificação (abre o Cofre) |

## 5. Pendências da Etapa 1

- [ ] Aprovar objetivos e nomes dos selos (seção 4).
- [ ] Regras gerais: progressão entre fases, reinício, desfazer, energia, seed, dificuldade.
- [ ] Recorte de escopo: quais bônus (seção 18 do enunciado) serão tentados.
