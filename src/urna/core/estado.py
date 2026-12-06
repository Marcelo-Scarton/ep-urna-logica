"""Estado do jogo nas fases de mapa e regras de movimento (docs/03-modelo-de-dados.md, seção 4).

Posição igual não significa estado igual: dois estados no mesmo vértice com pistas ou créditos
diferentes são distintos (Etapa 7 do roteiro; enigma da seção 8.2).
"""

from __future__ import annotations

from dataclasses import dataclass

from urna.core.grafo import Grafo
from urna.core.resultado import ResultadoAcao


@dataclass(frozen=True)
class Estado:
    """Posição, pistas coletadas e créditos restantes. Imutável: cada movimento cria outro."""

    posicao: str
    pistas: frozenset[str] = frozenset()
    creditos: int = 0

    COMPONENTES_CHAVE = ("posicao", "pistas", "creditos")
    COMPONENTES_POSSIVEIS = ("posicao", "pistas", "creditos", "portas")

    def portas_liberadas(self, grafo: Grafo) -> frozenset[str]:
        """Vértices com porta cuja exigência já está atendida (calculado, não armazenado)."""
        return frozenset(v.id for v in grafo.vertices() if v.exige and v.exige <= self.pistas)

    def chave(self, componentes: tuple[str, ...] = COMPONENTES_CHAVE, grafo: Grafo | None = None) -> tuple:
        """Chave canônica para a AVL, só com os ``componentes`` pedidos (Fase 4).

        Pistas e portas viram tuplas em ordem alfabética (o conjunto não tem ordem); créditos
        continuam inteiros (em texto, "10" < "2"). ``portas`` é derivado das pistas e exige o
        ``grafo``; aceito para o jogador constatar que ele não acrescenta distinção.
        """
        if not componentes or any(c not in self.COMPONENTES_POSSIVEIS for c in componentes):
            raise ValueError(f"Componentes de chave inválidos: {componentes!r}.")
        if "portas" in componentes and grafo is None:
            raise ValueError("O componente 'portas' exige o grafo.")
        valores = {
            "posicao": lambda: self.posicao,
            "pistas": lambda: tuple(sorted(self.pistas)),
            "creditos": lambda: self.creditos,
            "portas": lambda: tuple(sorted(self.portas_liberadas(grafo))),
        }
        return tuple(valores[c]() for c in componentes)


@dataclass(frozen=True)
class Movimento:
    """Resultado de tentar mover: aceito ou recusado (com a regra violada) e o estado resultante."""

    resultado: ResultadoAcao
    estado: Estado  # novo estado se aceito; o mesmo estado se recusado
    regra: str | None = None  # "M1", "M2" ou "M3" quando recusado
    pista_coletada: str | None = None

    @property
    def ok(self) -> bool:
        return self.resultado.ok


class RegrasDeMovimento:
    """Única implementação das regras de movimento (M1–M3), usada pelo modo manual, pela ÍRIS,
    pela verificação de impasse e pelo solver.

    Verificações, nesta ordem (uma recusa não altera o estado nem consome créditos):
    M1 existe canal; M2 a porta do destino está liberada; M3 há créditos para o custo.
    """

    def __init__(self, grafo: Grafo) -> None:
        self.grafo = grafo

    def mover(self, estado: Estado, destino: str) -> Movimento:
        origem = self.grafo.vertice(estado.posicao)
        alvo = self.grafo.vertice(destino)

        canal = self.grafo.canal(origem.id, alvo.id)
        if canal is None:
            return self._recusar(estado, "M1", f"Não há canal entre {origem.nome} e {alvo.nome}.")

        faltando = alvo.exige - estado.pistas
        if faltando:
            exigido = ", ".join(self.grafo.descrever_pista(p) for p in sorted(faltando))
            return self._recusar(estado, "M2", f"Acesso negado: {alvo.nome} exige {exigido}.")

        if estado.creditos < canal.custo:
            return self._recusar(
                estado, "M3", f"Créditos insuficientes: o trajeto custa {canal.custo}, restam {estado.creditos}."
            )

        coletada = alvo.pista if alvo.pista and alvo.pista not in estado.pistas else None
        novo = Estado(
            posicao=alvo.id,
            pistas=(estado.pistas | {alvo.pista}) if alvo.pista else estado.pistas,
            creditos=estado.creditos - canal.custo,
        )
        mensagem = f"Você entrou em {alvo.nome}."
        if coletada:
            mensagem += f" Pista encontrada: {self.grafo.descrever_pista(coletada)}!"
        return Movimento(ResultadoAcao.aceito(mensagem), novo, pista_coletada=coletada)

    def sucessores(self, estado: Estado) -> list[tuple[str, Estado]]:
        """Pares (destino, novo estado) dos movimentos válidos, em ordem alfabética do destino."""
        validos = []
        for destino in self.grafo.vizinhos(estado.posicao):
            movimento = self.mover(estado, destino)
            if movimento.ok:
                validos.append((destino, movimento.estado))
        return validos

    def percorrer(self, estado: Estado, caminho: list[str]) -> tuple[Estado, Movimento | None]:
        """Aplica os movimentos de ``caminho`` (sem a origem) em sequência.

        Devolve o estado final e, se algum movimento for recusado, esse movimento (o percurso
        para nele). Usado para validar rotas (seção 7.5 e Fase 5).
        """
        for destino in caminho:
            movimento = self.mover(estado, destino)
            if not movimento.ok:
                return estado, movimento
            estado = movimento.estado
        return estado, None

    @staticmethod
    def _recusar(estado: Estado, regra: str, mensagem: str) -> Movimento:
        return Movimento(ResultadoAcao.recusado(mensagem), estado, regra=regra)
