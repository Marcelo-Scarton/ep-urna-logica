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

O jogo funciona sem acesso à internet.

## Estrutura

```
src/urna/
├── core/   estruturas de dados e algoritmos (registro, gerador, ordenação…)
├── game/   regras das fases e da auditoria
└── web/    interface web (FastHTML)
tests/      testes automatizados (pytest)
docs/       documentação das etapas de desenvolvimento e registro de uso de IAG
```
