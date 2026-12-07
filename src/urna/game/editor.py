"""Editor de mapas (bônus, seção 18 do enunciado): montar novos mapas sem alterar o código.

O mapa é guardado como dados simples (``MapaEditado``) e salvo ou carregado em JSON. Para ser
aceito, ele passa por duas verificações:

1. **Estrutura**: identificadores válidos e únicos, canais entre sistemas existentes, partida e
   chegada definidas, e toda pista exigida por uma porta oferecida por algum sistema.
2. **Solução**: o próprio solver (BFS, DFS e A*, com as ``RegrasDeMovimento`` do jogo) precisa
   achar uma rota com os créditos definidos. Sem rota, o editor diz se faltam créditos ou se o
   destino é inalcançável.

O editor fica fora da campanha: a partida e as cinco fases não mudam. O mapa verificado pode ser
percorrido numa área de testes (``NavegacaoNoMapa``, a mesma das Fases 3 e 5).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from urna.core.busca import BuscaEmLargura
from urna.core.estado import Estado
from urna.core.grafo import Grafo, GrafoInvalidoError, Vertice
from urna.core.mapas import DESCRICAO_PISTAS, mapa_fase3, mapa_fase5
from urna.core.resultado import ResultadoAcao
from urna.game.navegacao import JogadaMapa, NavegacaoNoMapa
from urna.game.solver import Cenario, ComparacaoSolver, Solver

ID_SISTEMA = re.compile(r"^[A-Z][A-Z0-9]{0,3}$")  # cabe no círculo do mapa: A, RO, S1, NO2
ID_PISTA = re.compile(r"^[a-z][a-z0-9_]{0,23}$")  # ex.: autenticacao, laudo_1, chave_azul
CREDITOS_MAXIMOS = 30
SISTEMAS_MAXIMOS = 20


@dataclass
class SistemaEditado:
    id: str
    nome: str
    pista: str | None = None
    exige: tuple[str, ...] = ()


@dataclass
class MapaEditado:
    """Um mapa em edição: sistemas, canais, partida, chegada e créditos."""

    nome: str = "Novo mapa"
    sistemas: list[SistemaEditado] = field(default_factory=list)
    canais: list[tuple[str, str]] = field(default_factory=list)
    origem: str = "A"
    destino: str = "F"
    creditos: int = 6

    def sistema(self, id_sistema: str) -> SistemaEditado | None:
        return next((s for s in self.sistemas if s.id == id_sistema), None)

    @property
    def pistas_oferecidas(self) -> set[str]:
        return {s.pista for s in self.sistemas if s.pista}

    # --- Verificação de estrutura -------------------------------------------------------------

    def montar(self) -> tuple[Grafo | None, list[str]]:
        """O grafo do mapa e a lista de problemas; o grafo só existe se não houver problemas."""
        problemas: list[str] = []
        if not self.sistemas:
            problemas.append("O mapa não tem nenhum sistema.")
        grafo = Grafo({**DESCRICAO_PISTAS, **{p: f"a pista {p}" for p in self.pistas_oferecidas
                                              if p not in DESCRICAO_PISTAS}})
        for s in self.sistemas:
            if not ID_SISTEMA.match(s.id):
                problemas.append(f"Sistema {s.id!r}: use de 1 a 4 letras maiúsculas ou números, começando por letra.")
            if s.pista and not ID_PISTA.match(s.pista):
                problemas.append(f"Sistema {s.id}: pista {s.pista!r} inválida (letras minúsculas, números e _).")
            for exigida in s.exige:
                if exigida not in self.pistas_oferecidas:
                    problemas.append(f"Sistema {s.id}: a porta exige {exigida!r}, mas nenhum sistema oferece essa pista.")
            try:
                grafo.adicionar_vertice(Vertice(s.id, s.nome.strip() or s.id, s.pista or None, frozenset(s.exige)))
            except GrafoInvalidoError as erro:
                problemas.append(str(erro))
        for a, b in self.canais:
            try:
                grafo.conectar(a, b)
            except GrafoInvalidoError as erro:
                problemas.append(str(erro))
        for papel, id_sistema in (("partida", self.origem), ("chegada", self.destino)):
            if id_sistema not in grafo:
                problemas.append(f"O sistema de {papel} ({id_sistema or 'vazio'}) não existe no mapa.")
        if self.origem == self.destino:
            problemas.append("A partida e a chegada precisam ser sistemas diferentes.")
        if not 1 <= self.creditos <= CREDITOS_MAXIMOS:
            problemas.append(f"Os créditos devem ficar entre 1 e {CREDITOS_MAXIMOS}.")
        return (None if problemas else grafo), problemas

    def cenario(self) -> Cenario | None:
        grafo, problemas = self.montar()
        if problemas:
            return None
        return Cenario(self.nome, grafo, Estado(self.origem, frozenset(), self.creditos), self.destino)

    # --- JSON ----------------------------------------------------------------------------------

    def para_json(self) -> str:
        dados = {
            "nome": self.nome,
            "origem": self.origem,
            "destino": self.destino,
            "creditos": self.creditos,
            "sistemas": [{"id": s.id, "nome": s.nome, "pista": s.pista, "exige": list(s.exige)}
                         for s in self.sistemas],
            "canais": [list(c) for c in self.canais],
        }
        return json.dumps(dados, ensure_ascii=False, indent=2)

    @classmethod
    def de_json(cls, texto: str) -> MapaEditado:
        """Lê o JSON; erros de formato viram ``ValueError`` com a explicação."""
        try:
            dados = json.loads(texto)
            sistemas = [SistemaEditado(str(s["id"]), str(s.get("nome") or s["id"]), s.get("pista") or None,
                                       tuple(s.get("exige") or ())) for s in dados["sistemas"]]
            canais = [(str(a), str(b)) for a, b in dados.get("canais", [])]
            return cls(str(dados.get("nome") or "Mapa carregado"), sistemas, canais,
                       str(dados.get("origem", "A")), str(dados.get("destino", "F")), int(dados.get("creditos", 6)))
        except json.JSONDecodeError as erro:
            raise ValueError(f"O texto não é um JSON válido (linha {erro.lineno}, coluna {erro.colno}).") from None
        except KeyError as erro:
            raise ValueError(f"O JSON não segue o formato do mapa: falta o campo {erro}.") from None
        except (TypeError, ValueError):
            raise ValueError("O JSON não segue o formato do mapa: confira os tipos (créditos é um número; "
                             "sistemas é uma lista de objetos com id; canais, uma lista de pares).") from None

    @classmethod
    def do_grafo(cls, nome: str, grafo: Grafo, creditos: int, origem: str = "A", destino: str = "F") -> MapaEditado:
        """Mapa editável a partir de um grafo do jogo (modelos)."""
        sistemas = [SistemaEditado(v.id, v.nome, v.pista, tuple(sorted(v.exige))) for v in grafo.vertices()]
        canais = [(v.id, w) for v in grafo.vertices() for w in grafo.vizinhos(v.id) if v.id < w]
        return cls(nome, sistemas, canais, origem, destino, creditos)


@dataclass(frozen=True)
class Verificacao:
    """Resultado da verificação: problemas de estrutura ou a comparação do solver."""

    problemas: list[str]
    comparacao: ComparacaoSolver | None = None
    diagnostico: str = ""

    @property
    def aprovado(self) -> bool:
        return not self.problemas and self.comparacao is not None and self.comparacao.bfs.encontrou


MODELOS = {
    "fase3": ("Mapa da Fase 3", lambda: MapaEditado.do_grafo("Mapa da Fase 3", mapa_fase3(), 6)),
    "fase5": ("Mapa da Fase 5 (laudo da Seção 1)", lambda: MapaEditado.do_grafo("Mapa da Fase 5", mapa_fase5([1]), 8)),
    "vazio": ("Mapa mínimo (só partida e chegada)", lambda: MapaEditado(
        "Novo mapa", [SistemaEditado("A", "Central de Auditoria"), SistemaEditado("F", "Centro de Validação")],
        [("A", "F")], "A", "F", 3)),
}


class EditorDeMapas:
    """O mapa em edição de uma sessão, com as operações do editor e a área de testes."""

    def __init__(self) -> None:
        self.carregar_modelo("fase3")

    def carregar_modelo(self, modelo: str) -> ResultadoAcao:
        if modelo not in MODELOS:
            return ResultadoAcao.recusado(f"Modelo desconhecido: {modelo!r}.")
        nome, criar = MODELOS[modelo]
        self.mapa = criar()
        self.teste: NavegacaoNoMapa | None = None
        return ResultadoAcao.aceito(f"Modelo carregado: {nome}.")

    # --- Edição -------------------------------------------------------------------------------

    def salvar_sistema(self, id_sistema: str, nome: str, pista: str = "", exige: tuple[str, ...] = ()) -> ResultadoAcao:
        """Acrescenta o sistema ou, se o id já existir, atualiza nome, pista e porta."""
        id_sistema, pista = id_sistema.strip().upper(), pista.strip().lower()
        exige = tuple(sorted({p.strip().lower() for p in exige if p.strip()}))
        if not ID_SISTEMA.match(id_sistema):
            return ResultadoAcao.recusado("Identificador: de 1 a 4 letras maiúsculas ou números, começando por letra.")
        if pista and not ID_PISTA.match(pista):
            return ResultadoAcao.recusado("Pista: letras minúsculas, números e _ (ex.: chave_azul).")
        if pista and pista in exige:
            return ResultadoAcao.recusado("Um sistema não pode exigir a própria pista para entrar.")
        existente = self.mapa.sistema(id_sistema)
        if existente is None and len(self.mapa.sistemas) >= SISTEMAS_MAXIMOS:
            return ResultadoAcao.recusado(f"O editor aceita até {SISTEMAS_MAXIMOS} sistemas.")
        novo = SistemaEditado(id_sistema, nome.strip() or id_sistema, pista or None, exige)
        if existente is None:
            self.mapa.sistemas.append(novo)
            return self._alterado(f"Sistema {id_sistema} acrescentado.")
        self.mapa.sistemas[self.mapa.sistemas.index(existente)] = novo
        return self._alterado(f"Sistema {id_sistema} atualizado.")

    def remover_sistema(self, id_sistema: str) -> ResultadoAcao:
        sistema = self.mapa.sistema(id_sistema)
        if sistema is None:
            return ResultadoAcao.recusado(f"Não há sistema {id_sistema!r}.")
        self.mapa.sistemas.remove(sistema)
        removidos = [c for c in self.mapa.canais if id_sistema in c]
        self.mapa.canais = [c for c in self.mapa.canais if id_sistema not in c]
        return self._alterado(f"Sistema {id_sistema} removido, com {len(removidos)} canal(is).")

    def conectar(self, a: str, b: str) -> ResultadoAcao:
        a, b = a.strip().upper(), b.strip().upper()
        if self.mapa.sistema(a) is None or self.mapa.sistema(b) is None:
            return ResultadoAcao.recusado("Escolha dois sistemas existentes.")
        if a == b:
            return ResultadoAcao.recusado("Um sistema não se liga a si mesmo.")
        if self._canal(a, b) is not None:
            return ResultadoAcao.recusado(f"O canal {a}–{b} já existe.")
        self.mapa.canais.append((a, b))
        return self._alterado(f"Canal {a}–{b} criado.")

    def desconectar(self, a: str, b: str) -> ResultadoAcao:
        canal = self._canal(a.strip().upper(), b.strip().upper())
        if canal is None:
            return ResultadoAcao.recusado(f"Não há canal {a}–{b}.")
        self.mapa.canais.remove(canal)
        return self._alterado(f"Canal {a}–{b} removido.")

    def definir_partida(self, nome: str, origem: str, destino: str, creditos: int) -> ResultadoAcao:
        if not 1 <= creditos <= CREDITOS_MAXIMOS:
            return ResultadoAcao.recusado(f"Os créditos devem ficar entre 1 e {CREDITOS_MAXIMOS}.")
        self.mapa.nome = nome.strip() or self.mapa.nome
        self.mapa.origem, self.mapa.destino, self.mapa.creditos = origem.strip().upper(), destino.strip().upper(), creditos
        return self._alterado("Partida, chegada e créditos atualizados.")

    def carregar_json(self, texto: str) -> ResultadoAcao:
        try:
            self.mapa = MapaEditado.de_json(texto)
        except ValueError as erro:
            return ResultadoAcao.recusado(str(erro))
        return self._alterado(f"Mapa carregado: {self.mapa.nome}, {len(self.mapa.sistemas)} sistemas.")

    # --- Verificação e testes -----------------------------------------------------------------

    def verificar(self) -> Verificacao:
        """Estrutura e, se ela estiver certa, o solver no mapa com os créditos definidos."""
        cenario = self.mapa.cenario()
        if cenario is None:
            return Verificacao(self.mapa.montar()[1])
        comparacao = Solver().resolver(cenario)
        if comparacao.bfs.encontrou:
            return Verificacao([], comparacao, f"Mapa com solução: a rota mínima custa {comparacao.bfs.custo} "
                                               f"de {self.mapa.creditos} créditos.")
        return Verificacao([], comparacao, self._sem_solucao(cenario))

    def testar(self) -> ResultadoAcao:
        """Abre a área de testes com o mapa, se ele tiver solução."""
        verificacao = self.verificar()
        if not verificacao.aprovado:
            return ResultadoAcao.recusado("Só é possível testar um mapa verificado e com solução.")
        cenario = verificacao.comparacao.cenario
        self.teste = NavegacaoNoMapa(cenario.grafo, cenario.inicial, cenario.destino)
        return ResultadoAcao.aceito("Área de testes aberta: percorra o mapa como na Fase 3.")

    def mover(self, destino: str) -> JogadaMapa:
        if self.teste is None:
            return JogadaMapa(ResultadoAcao.recusado("Abra a área de testes primeiro."))
        return self.teste.mover(destino)

    def desfazer(self) -> JogadaMapa:
        if self.teste is None:
            return JogadaMapa(ResultadoAcao.recusado("Abra a área de testes primeiro."))
        return self.teste.desfazer()

    # --- Auxiliares ---------------------------------------------------------------------------

    def _alterado(self, mensagem: str) -> ResultadoAcao:
        self.teste = None  # o mapa mudou: o teste anterior não vale mais
        return ResultadoAcao.aceito(mensagem)

    def _canal(self, a: str, b: str) -> tuple[str, str] | None:
        return next((c for c in self.mapa.canais if set(c) == {a, b}), None)

    @staticmethod
    def _sem_solucao(cenario: Cenario) -> str:
        """Diagnóstico de um mapa sem rota: faltam créditos ou o destino é inalcançável."""
        grafo = cenario.grafo
        folgado = Cenario(cenario.nome, grafo, Estado(cenario.inicial.posicao, frozenset(),
                                                      grafo.num_vertices * max(grafo.num_canais, 1)), cenario.destino)
        com_folga = BuscaEmLargura().executar(folgado.problema())
        if com_folga.encontrou:
            return (f"Sem solução com {cenario.inicial.creditos} créditos: a rota mínima custa "
                    f"{com_folga.custo}. Aumente os créditos ou encurte o caminho.")
        return ("Sem solução: o destino é inalcançável, mesmo com créditos de sobra. Confira se os canais "
                "ligam a partida à chegada e se cada pista exigida pode ser coletada antes da porta.")
