# Urna Lógica: O Enigma da Eleição de Verídia

Jogo de lógica e investigação desenvolvido como Exercício Programa da disciplina
**Estruturas de Dados e Análise de Algoritmos** (Mestrado Profissional em Computação Aplicada — IPT).

> Verídia, seus locais, registros, códigos e opções são inteiramente fictícios. O jogo não
> representa nenhuma eleição, pessoa, partido ou resultado real.

**Jogar online:** <https://ep-urna-logica.onrender.com> (plano gratuito: o primeiro acesso após um período sem uso pode levar
cerca de um minuto; veja [Publicação](#publicação-render)).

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
2. Na tela inicial, clique em **Começar partida** e informe um codinome (opcional).
3. Leia a fala da ÍRIS no início de cada fase: ela explica o objetivo e o que será verificado.
4. Ao conquistar o selo, use **Avançar para a próxima fase**. Se travar, **Reiniciar fase** recomeça só a fase atual.
   Ações inválidas nunca estragam a partida: são recusadas com uma mensagem explicando o motivo.

| Fase | O que fazer | Como vencer |
|---|---|---|
| 1 — O Arquivo Embaralhado | Escolha os campos do critério (até três) e o algoritmo (Bubble, Merge ou Quick Sort) e ordene o lote. Pode ordenar várias vezes seguidas. | Lote em ordem de zona → seção → horário, sem perder nenhum registro. Dica: ordenar em passadas sucessivas só funciona com algoritmos estáveis. |
| 2 — A Central de Triagem | As evidências chegam numa **fila**. Mande cada uma para a **custódia**, para a **quarentena** (assinatura inválida) ou para a **pilha** de espera. As estruturas são redesenhadas a cada ação, e a evidência desliza até o destino. Há **Desfazer**. | Custódia com todas as evidências válidas em ordem de horário, fila e pilha vazias. |
| 3 — O Mapa das Seções | Clique nos sistemas do mapa para se mover. Cada canal custa 1 crédito; alguns sistemas exigem pistas coletadas em outros. Há **Desfazer**. | Chegar ao Centro de Validação (F) com as pistas exigidas e sem esgotar os créditos. A ÍRIS avisa se não houver mais saída. |
| 4 — O Cofre dos Estados | Monte a **chave de estado** (posição, pistas, créditos, portas); uma prévia mostra se situações diferentes do mapa ficariam com a mesma chave. Veja a ÍRIS explorar o mapa guardando estados numa árvore AVL, redesenhada a cada passo. Depois consulte o cofre. | Rota encontrada sem colisões, e duas consultas: um estado visitado e um nunca visitado. |
| 5 — A Auditoria Final | Escolha o lote pelo tamanho do desafio (laudos a coletar e rota mínima), organize-o, faça a triagem das divergências e percorra o mapa buscando os laudos exigidos. | Relatório final com veredito "Trilha consistente". |

No menu superior, **Resolver** é o modo automático: a ÍRIS joga as cinco fases sozinha, com os mesmos dados
e as mesmas regras da sua partida, resolvendo cada fase por busca, e mostra as jogadas, as métricas, a
comparação BFS × DFS × A* (com a árvore de busca passo a passo) e o relatório final, sem alterar a sua partida; **Resultados** mede o desempenho das ordenações; **Instruções** resume as
regras dentro do próprio jogo. **Editor** (bônus) monta mapas novos (sistemas, canais, pistas, portas e créditos),
verifica pelo solver se têm solução, permite percorrê-los numa área de testes e salvá-los em JSON, sem mexer na partida.

## Como executar

Requisito: [uv](https://docs.astral.sh/uv/getting-started/installation/). O uv instala
automaticamente o Python 3.12 e as dependências exatas fixadas em `uv.lock`.

```bash
uv run urna        # inicia o jogo; abra http://127.0.0.1:5001 no navegador
uv run pytest      # executa os testes
```

O jogo funciona sem acesso à internet: o htmx e o estilo são servidos pelo próprio projeto, e
todas as ações também funcionam sem JavaScript.

## Publicação (Render)

O jogo está publicado em <https://ep-urna-logica.onrender.com>, como *Web Service* gratuito no [Render](https://render.com), a
partir do branch `main`. A configuração está em `render.yaml`:

- build: `uv sync --frozen && uv cache prune --ci` (o Render detecta o `uv.lock` e usa o uv);
- start: `uv run --frozen urna`;
- nenhuma variável de ambiente: o Render define `PORT`, e com ela o jogo passa a atender
  conexões externas (sem `PORT`, continua em `127.0.0.1:5001`). A chave que assina o cookie da
  sessão é gerada pelo FastHTML a cada início, o que não traz perda extra, já que as partidas
  também se perdem quando o serviço reinicia.

Para publicar: no painel do Render, crie um *Web Service* com esses comandos (ou use **New →
Blueprint** com este repositório). Cada push no `main` publica uma nova versão.

Limitações do plano gratuito: o serviço dorme após 15 minutos sem acesso, e o primeiro acesso
depois disso leva cerca de um minuto. Como as partidas ficam na memória do servidor (sem banco
de dados), uma partida em andamento se perde quando o serviço dorme ou reinicia.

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
