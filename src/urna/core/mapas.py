"""Mapas das fases (docs/02-regras.md, seções 3.1 e 5.3).

Cenário 1: mapa da Fase 3 (8 vértices, 10 canais).
Cenário 2: mapa da Fase 5 (12 vértices, 16 canais), com os laudos exigidos em F variáveis.
"""

from __future__ import annotations

from collections.abc import Iterable

from urna.core.grafo import Grafo, Vertice

ORIGEM = "A"
DESTINO = "F"

AUTENTICACAO = "autenticacao"
SEQUENCIA = "sequencia"
SECOES = (1, 2, 3, 4)


def laudo(secao: int) -> str:
    return f"laudo_{secao}"


DESCRICAO_PISTAS = {
    AUTENTICACAO: "a credencial de autenticação",
    SEQUENCIA: "o registro de sequência",
    **{laudo(s): f"o laudo da Seção {s}" for s in SECOES},
}

CREDITOS_FASE3 = 6


def mapa_fase3() -> Grafo:
    """Rede de auditoria da Fase 3 (cenário 1)."""
    grafo = Grafo(DESCRICAO_PISTAS)
    for vertice in (
        Vertice("A", "Central de Auditoria"),
        Vertice("B", "Arquivo Norte"),
        Vertice("C", "Arquivo Sul"),
        Vertice("D", "Unidade Leste", pista=AUTENTICACAO),
        Vertice("E", "Unidade Oeste", pista=SEQUENCIA),
        Vertice("F", "Centro de Validação", exige=frozenset({AUTENTICACAO})),
        Vertice("G", "Arquivo Oeste", exige=frozenset({SEQUENCIA})),
        Vertice("H", "Nó de Retransmissão"),
    ):
        grafo.adicionar_vertice(vertice)
    for origem, destino in (
        ("A", "B"), ("A", "C"), ("B", "C"), ("B", "H"), ("C", "H"),
        ("H", "F"), ("H", "D"), ("C", "E"), ("E", "G"), ("G", "D"),
    ):  # fmt: skip
        grafo.conectar(origem, destino)
    return grafo


def mapa_fase5(secoes_exigidas: Iterable[int]) -> Grafo:
    """Rede da Fase 5 (cenário 2); F exige o laudo de cada seção em ``secoes_exigidas``."""
    exigidas = frozenset(secoes_exigidas)
    if not exigidas or not exigidas <= set(SECOES):
        raise ValueError(f"Seções exigidas devem ser um subconjunto não vazio de {SECOES}.")

    grafo = Grafo(DESCRICAO_PISTAS)
    for vertice in (
        Vertice("A", "Central de Auditoria"),
        Vertice("B", "Arquivo de Backup"),
        Vertice("F", "Centro de Validação", exige=frozenset(laudo(s) for s in exigidas)),
        Vertice("H", "Nó de Retransmissão Central"),
        Vertice("RO", "Roteador Oeste"),
        Vertice("RL", "Roteador Leste"),
        Vertice("RN", "Roteador Norte"),
        Vertice("RS", "Roteador Sul"),
        *(Vertice(f"S{s}", f"Unidade da Seção {s}", pista=laudo(s)) for s in SECOES),
    ):
        grafo.adicionar_vertice(vertice)
    for origem, destino in (
        ("A", "RO"), ("A", "B"), ("RO", "H"), ("H", "RL"), ("RL", "F"),
        ("RO", "S1"), ("RO", "S3"), ("RL", "S2"), ("RL", "S4"),
        ("RN", "S1"), ("RN", "S2"), ("RN", "H"),
        ("RS", "S3"), ("RS", "S4"), ("RS", "H"), ("B", "S3"),
    ):  # fmt: skip
        grafo.conectar(origem, destino)
    return grafo
