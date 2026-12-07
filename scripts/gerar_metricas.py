"""Gera docs/05-metricas.md com as métricas da seção 15.1 do enunciado.

Uso: ``uv run python scripts/gerar_metricas.py [seed]``

Contagens (comparações, movimentações, estados, rotações) são determinísticas para a seed;
tempos variam entre execuções e máquinas, por isso são médias de várias repetições e vêm
acompanhados do ambiente de execução.
"""

from __future__ import annotations

import math
import sys
from datetime import date
from pathlib import Path

from urna.core.busca import BuscaAEstrela, BuscaEmLargura, BuscaEmProfundidade, ProblemaDoMapa
from urna.core.gerador import GeradorDeLotes
from urna.core.medicao import MedidorDeDesempenho
from urna.core.ordenacao import ORDENADORES, chave_por_campos
from urna.game.fase4 import Fase4
from urna.game.solver import Cenario

REPETICOES_BUSCA = 5
SAIDA = Path(__file__).resolve().parent.parent / "docs" / "05-metricas.md"


def tabela(cabecalho: list[str], linhas: list[list]) -> str:
    texto = "| " + " | ".join(cabecalho) + " |\n|" + "---|" * len(cabecalho) + "\n"
    return texto + "".join("| " + " | ".join(str(v) for v in linha) + " |\n" for linha in linhas)


def ordenacao_aleatoria(seed: int) -> str:
    linhas = [
        [l.tamanho, l.algoritmo, f"{l.tempo_medio_ms:.2f}", f"{l.tempo_min_ms:.2f}", f"{l.tempo_max_ms:.2f}",
         l.comparacoes, l.previsao_comparacoes, l.movimentacoes]
        for l in MedidorDeDesempenho(seed).medir()
    ]
    return tabela(["n", "algoritmo", "média (ms)", "mín.", "máx.", "comparações", "previsão", "movimentações"], linhas)


def ordenacao_por_entrada(seed: int, n: int = 2000) -> str:
    chave = chave_por_campos("zona", "secao", "timestamp")
    gerador = GeradorDeLotes(seed)
    aleatoria = gerador.embaralhar(gerador.gerar(n))
    ordenada = sorted(aleatoria, key=chave)
    entradas = {"aleatória": aleatoria, "já ordenada": ordenada, "invertida": ordenada[::-1]}
    linhas = []
    for nome, entrada in entradas.items():
        for ordenador in ORDENADORES.values():
            r = ordenador.ordenar(entrada, chave)
            linhas.append([nome, ordenador.nome, r.comparacoes, r.movimentacoes, f"{r.tempo_ms:.2f}"])
    return tabela(["entrada", "algoritmo", "comparações", "movimentações", "tempo (ms)"], linhas)


def cenarios() -> list[Cenario]:
    return [
        Cenario.mapa_da_fase3(),
        Cenario.mapa_da_fase5({2}),
        Cenario.mapa_da_fase5({1, 3}),
        Cenario.mapa_da_fase5({1, 2, 3, 4}),
    ]


def espaco_de_estados(cenario: Cenario) -> int:
    """Estados alcançáveis com os créditos do cenário (BFS sem objetivo)."""
    problema = ProblemaDoMapa(cenario.regras, cenario.inicial, destino="(nenhum)")
    return BuscaEmLargura().executar(problema).cofre.inseridos


def buscas() -> str:
    linhas = []
    for cenario, rotulo in zip(cenarios(), ["1", "2a", "2b", "2c"]):
        total = espaco_de_estados(cenario)
        for busca in (BuscaEmLargura(), BuscaEmProfundidade(), BuscaAEstrela()):
            execucoes = [busca.executar(cenario.problema()) for _ in range(REPETICOES_BUSCA)]
            r = execucoes[0]
            tempo = sum(e.tempo_ms for e in execucoes) / len(execucoes)
            limite = 1.44 * math.log2(r.cofre.inseridos + 2)
            linhas.append([
                rotulo, cenario.inicial.creditos, total, r.algoritmo.upper(),
                " → ".join(["A", *r.acoes]), r.custo, r.estados_explorados, r.cofre.inseridos,
                r.max_fronteira, f"{tempo:.2f}", f"{r.altura_avl} (≤ {limite:.1f})", r.rotacoes, r.repetidos,
            ])
    return tabela(
        ["cenário", "créditos", "estados alcançáveis", "busca", "caminho", "custo", "expandidos",
         "no cofre", "máx. fronteira", "tempo médio (ms)", "altura AVL (limite)", "rotações", "repetidos"],
        linhas,
    )


def chaves_fase4() -> str:
    linhas = []
    for componentes in [("posicao",), ("posicao", "creditos"), ("posicao", "pistas"),
                        ("posicao", "pistas", "creditos"), ("posicao", "pistas", "creditos", "portas")]:
        fase = Fase4()
        fase.explorar(componentes)
        r = fase.exploracao
        linhas.append([" + ".join(componentes), "sim" if r.encontrou else "não", r.custo or "—",
                       r.cofre.inseridos, r.repetidos, r.colisoes, r.altura_avl, r.rotacoes])
    return tabela(["chave", "rota", "custo", "no cofre", "repetidos", "colisões", "altura", "rotações"], linhas)


def main() -> None:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
    texto = f"""# Métricas de desempenho (seção 15.1)

Gerado por `uv run python scripts/gerar_metricas.py {seed}` em {date.today():%d/%m/%Y}.

- **Ambiente**: {MedidorDeDesempenho.ambiente()}
- **Seed**: {seed}. Contagens são determinísticas para a seed; tempos variam entre execuções.
- **Repetições**: {MedidorDeDesempenho.REPETICOES} por tamanho nas ordenações; {REPETICOES_BUSCA} por
  cenário nas buscas (tempo = média). Não comparar tempos de máquinas diferentes.

## 1. Ordenação — lote aleatório

Chave composta (zona, seção, horário). Os três algoritmos recebem o mesmo vetor embaralhado.
Previsão: n(n−1)/2 comparações no Bubble (pior caso); n·log₂n nos demais (ordem de grandeza).

{ordenacao_aleatoria(seed)}
## 2. Ordenação — efeito da entrada (n = 2000)

{ordenacao_por_entrada(seed)}
## 3. Buscas — BFS × DFS × A* por cenário

Cenário 1: mapa da Fase 3. Cenários 2a/2b/2c: mapa da Fase 5 exigindo 1, 2 e 4 laudos
(créditos = custo mínimo + 2). "Estados alcançáveis" conta todo o espaço de estados com esses
créditos; "expandidos" é quantos a busca examinou até parar; o limite da altura AVL é
1,44·log₂(n + 2). O A* (bônus) usa a estimativa de canais até o destino passando pelos laudos
pendentes; a máx. fronteira dele é o tamanho da fila de prioridade.

{buscas()}
## 4. Fase 4 — efeito da chave de estado (BFS no mapa da Fase 3)

{chaves_fase4()}"""
    SAIDA.write_text(texto, encoding="utf-8")
    print(f"Métricas gravadas em {SAIDA}")


if __name__ == "__main__":
    main()
