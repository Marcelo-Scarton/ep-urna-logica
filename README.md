# Urna Lógica: O Enigma da Eleição de Verídia

Jogo de lógica e investigação desenvolvido como Exercício Programa da disciplina
**Estruturas de Dados e Análise de Algoritmos** (Mestrado Profissional em Computação Aplicada — IPT).

> Verídia, seus locais, registros, códigos e opções são inteiramente fictícios.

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
