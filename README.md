# Urna Lógica: O Enigma da Eleição de Verídia

Jogo de lógica e investigação desenvolvido como Exercício Programa da disciplina
**Estruturas de Dados e Análise de Algoritmos** (Mestrado Profissional em Computação Aplicada — IPT).

> Verídia, seus locais, registros, códigos e opções são inteiramente fictícios. O jogo não
> representa nenhuma eleição, pessoa, partido ou resultado real.

## A história

Em Verídia, uma **falha de sincronização** — técnica, não fraude — embaralhou os registros da
apuração simulada, derrubou conexões da rede de auditoria e fragmentou a trilha de processamento.
Você é um **Analista de Integridade de Dados** da Comissão Independente de Verificação e conta com
a **ÍRIS**, o sistema de apoio da comissão, que explica cada desafio e comenta suas ações.

Sua missão é recuperar os **cinco selos de auditoria**, um por fase, e abrir o **Cofre de
Verificação**. A auditoria verifica a consistência dos dados, nunca quem venceu: as opções de voto
são apenas números de 1 a 5.

## Como jogar

1. Inicie o jogo (veja [Como executar](#como-executar)) e abra o endereço no navegador.
2. Na tela inicial, clique em **Começar partida**, informe um codinome e, se quiser, uma **seed**: um número
   inteiro de 0 a 99999 que gera os registros da partida (Fase 1 e lotes da Fase 5). A mesma seed gera sempre a mesma
   partida; a sugestão, 42, é a usada nos testes e no relatório. As Fases 2, 3 e 4 têm dados fixos.
3. Leia a fala da ÍRIS no início de cada fase: ela explica o objetivo e o que será verificado.
4. Ao conquistar o selo, use **Avançar para a próxima fase**. Se travar, **Reiniciar fase** recomeça só a fase atual.
   Ações inválidas nunca estragam a partida: são recusadas com uma mensagem explicando o motivo.

| Fase | O que fazer | Como vencer |
|---|---|---|
| 1 — O Arquivo Embaralhado | Escolha os campos do critério (até três) e o algoritmo (Bubble, Merge ou Quick Sort) e ordene o lote. Pode ordenar várias vezes seguidas. | Lote em ordem de zona → seção → horário, sem perder nenhum registro. Dica: ordenar em passadas sucessivas só funciona com algoritmos estáveis. |
| 2 — A Central de Triagem | As evidências chegam numa **fila**. Mande cada uma para a **custódia**, para a **quarentena** (assinatura inválida) ou para a **pilha** de espera. Há **Desfazer**. | Custódia com todas as evidências válidas em ordem de horário, fila e pilha vazias. |
| 3 — O Mapa das Seções | Clique nos sistemas do mapa para se mover. Cada canal custa 1 crédito; alguns sistemas exigem pistas coletadas em outros. Há **Desfazer**. | Chegar ao Centro de Validação (F) com as pistas exigidas e sem esgotar os créditos. A ÍRIS avisa se não houver mais saída. |
| 4 — O Cofre dos Estados | Monte a **chave de estado** (posição, pistas, créditos, portas) e veja a ÍRIS explorar o mapa guardando estados numa árvore AVL, passo a passo ou de uma vez. Depois consulte o cofre. | Rota encontrada sem colisões, e duas consultas: um estado visitado e um nunca visitado. |
| 5 — A Auditoria Final | Escolha a zona, organize o lote, faça a triagem das divergências e percorra o mapa buscando os laudos exigidos. | Relatório final com veredito "Trilha consistente". |

No menu superior, **Resolver** é o modo automático: a ÍRIS joga as cinco fases sozinha, com a seed da sua
partida (ou a padrão) e as mesmas regras, resolvendo cada fase por busca, e mostra as jogadas, as métricas, a
comparação BFS × DFS e o relatório final, sem alterar a sua partida; **Resultados** mede o desempenho das ordenações; **Instruções** resume as
regras dentro do próprio jogo.

## Como executar

Requisito: [uv](https://docs.astral.sh/uv/getting-started/installation/). O uv instala
automaticamente o Python 3.12 e as dependências exatas fixadas em `uv.lock`.

```bash
uv run urna        # inicia o jogo; abra http://127.0.0.1:5001 no navegador
uv run pytest      # executa os testes
```

O jogo funciona sem acesso à internet: o htmx e o estilo são servidos pelo próprio projeto, e
todas as ações também funcionam sem JavaScript.

## Estrutura

```
src/urna/
├── core/   estruturas de dados e algoritmos (pilha, fila, lista, AVL, ordenações, grafo, BFS/DFS…)
├── game/   regras das fases, da campanha e do solver
└── web/    interface web (FastHTML): telas, painéis, mapa em SVG, narrativa e arquivos estáticos
tests/      testes automatizados (pytest)
docs/       documentação das etapas de desenvolvimento e registro de uso de IAG
```

## Relatório técnico

```bash
uv run python scripts/gerar_metricas.py      # atualiza docs/05-metricas.md
uv run python scripts/gerar_relatorio_pdf.py # gera docs/relatorio-tecnico.pdf (requer Google Chrome)
```
