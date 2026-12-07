"""Painéis de domínio reaproveitados entre as fases: registros e ordenação (Fases 1 e 5),
triagem (Fases 2 e 5), mapa (Fases 3 e 5) e solver (Fase 5 e menu "Resolver")."""

from __future__ import annotations

from dataclasses import dataclass

from fasthtml.common import (
    H3,
    Button,
    Code,
    Div,
    Label,
    Li,
    Option,
    P,
    Select,
    Span,
    Table,
    Tbody,
    Td,
    Th,
    Thead,
    Tr,
    Ul,
)

from urna.core.evidencia import Evidencia
from urna.core.ordenacao import ORDENADORES
from urna.core.registro import Registro, Status
from urna.game.navegacao import JogadaMapa, NavegacaoNoMapa
from urna.game.organizacao import JogadaOrdenacao, OrganizadorDeLote
from urna.game.solver import ComparacaoSolver
from urna.game.triagem import Destino, JogadaTriagem, Origem, Triagem
from urna.web.componentes import (
    acao,
    formulario,
    mensagem,
    nome_da_pista,
    resultado,
)
from urna.web.mapa_svg import desenhar_mapa


def tabela(cabecalho, linhas, classes_linha=None):
    classes_linha = classes_linha or [""] * len(linhas)
    return Div(
        Table(
            Thead(Tr(*[Th(c) for c in cabecalho])),
            Tbody(*[Tr(*[Td(v) for v in linha], cls=c) for linha, c in zip(linhas, classes_linha)]),
        ),
        cls="tabela-rolavel",
    )


# --- Registros e ordenação ----------------------------------------------------------------------


def tabela_registros(registros: list[Registro]):
    linhas, classes = [], []
    for i, r in enumerate(registros, start=1):
        situacao = r.status.value + (f" · {r.motivo.value}" if r.motivo else "")
        linhas.append((i, r.id_registro, r.zona, r.secao, r.opcao, r.horario, situacao))
        classes.append("destaque" if r.status is Status.DIVERGENTE else "")
    return tabela(("#", "Identificador", "Zona", "Seção", "Opção", "Horário", "Situação"), linhas, classes)


def formulario_ordenacao(url: str, organizador: OrganizadorDeLote):
    """Critérios e algoritmo, já preenchidos com a última escolha do jogador."""
    campos, algoritmo = organizador.ultima_escolha
    algoritmos = [Option(f"{nome.capitalize()} Sort", value=nome, selected=nome == algoritmo) for nome in ORDENADORES]
    return Div(H3("Ordenar o lote"), formulario(
        url,
        Div(
            criterios_de_ordenacao(campos),
            Label("Algoritmo", Select(*algoritmos, name="algoritmo")),
            Button("Ordenar", cls="principal"),
            cls="linha-form",
        ),
    ), cls="painel")


def criterios_de_ordenacao(campos: tuple[str, ...] = ()):
    """Os três seletores de critério. Um campo já usado não aparece nos outros seletores, e um
    critério só fica disponível depois do anterior. A cada mudança, o htmx pede ao servidor os
    seletores redesenhados (rota ``/ordenacao/criterios``); sem JavaScript, o servidor recusa
    campos repetidos ao ordenar."""
    # Sem escolha, o 1º seletor mostra o primeiro campo: ele já conta como escolhido.
    escolhidos = normalizar_criterios(campos) or (next(iter(OrganizadorDeLote.CAMPOS_ORDENAVEIS)),)
    seletores = []
    for i in range(OrganizadorDeLote.MAX_CRITERIOS):
        atual = escolhidos[i] if i < len(escolhidos) else ""
        usados_nos_outros = set(escolhidos) - {atual}
        opcoes = [] if i == 0 else [Option("(nenhum)", value="")]
        opcoes += [Option(rotulo, value=campo, selected=campo == atual)
                   for campo, rotulo in OrganizadorDeLote.CAMPOS_ORDENAVEIS.items() if campo not in usados_nos_outros]
        bloqueado = i > len(escolhidos)  # só abre depois que o critério anterior foi escolhido
        seletores.append(Label(f"{i + 1}º critério", Select(*opcoes, name=f"criterio{i + 1}", disabled=bloqueado)))
    return Div(*seletores, id="criterios", cls="criterios", hx_get="/ordenacao/criterios",
               hx_trigger="change", hx_target="this", hx_swap="outerHTML", hx_include="this")


def normalizar_criterios(campos) -> tuple[str, ...]:
    """Campos válidos, na ordem, sem vazios nem repetições: ("zona", "", "zona", "secao") → ("zona", "secao")."""
    resultado: list[str] = []
    for campo in campos:
        if campo in OrganizadorDeLote.CAMPOS_ORDENAVEIS and campo not in resultado:
            resultado.append(campo)
    return tuple(resultado[: OrganizadorDeLote.MAX_CRITERIOS])


def resultado_ordenacao(jogada: JogadaOrdenacao | None):
    if jogada is None:
        return ""
    if not jogada.acao:
        return resultado(jogada.acao)
    o = jogada.ordenacao
    return Div(
        mensagem(
            f"{o.algoritmo.capitalize()} Sort · {o.comparacoes} comparações · "
            f"{o.movimentacoes} movimentações · {o.tempo_ms:.3f} ms"
        ),
        resultado(jogada.integridade),
        resultado(jogada.ordem),
        Div(P(jogada.dica), cls="iris") if jogada.dica else "",
    )


# --- Triagem -----------------------------------------------------------------------------------


def cartao(evidencia: Evidencia, frente: bool = False):
    assinatura = "✓ válida" if evidencia.assinatura_valida else "✗ inválida"
    detalhes = f" · seção {evidencia.secao} · {evidencia.id_registro}" if evidencia.id_registro else ""
    classes = "cartao " + ("valida" if evidencia.assinatura_valida else "invalida") + (" frente" if frente else "")
    return Span(f"{evidencia.id_evidencia} · {evidencia.horario} · {assinatura}{detalhes}", cls=classes)


def sequencia(evidencias: list[Evidencia], separador: str = "→", destacar_primeira: bool = False):
    if not evidencias:
        return Span("vazia", cls="vazio")
    itens = []
    for i, e in enumerate(evidencias):
        if i:
            itens.append(Span(separador, cls="seta"))
        itens.append(cartao(e, frente=destacar_primeira and i == 0))
    return Div(*itens, cls="estrutura")


def custodia_esperada(triagem: Triagem):
    """Objetivo da triagem, calculado pelas regras: itens já na custódia marcados, próximo em destaque."""
    na_custodia = {e.id_evidencia for e in triagem.custodia}
    esperada = triagem.custodia_esperada
    proxima = next((e.id_evidencia for e in esperada if e.id_evidencia not in na_custodia), None)
    itens = []
    for i, e in enumerate(esperada):
        if i:
            itens.append(Span("→", cls="seta"))
        situacao = "feita" if e.id_evidencia in na_custodia else "proxima" if e.id_evidencia == proxima else ""
        rotulo = ("✓ " if situacao == "feita" else "") + f"{e.id_evidencia} · {e.horario}"
        itens.append(Span(rotulo, cls=f"meta {situacao}".strip(), title="próxima esperada" if situacao == "proxima" else None))
    return Div(
        H3("Custódia esperada"),
        P("Pelas regras: só as evidências com assinatura válida (R1), em ordem crescente de horário (R2).",
          cls="apagado dica"),
        Div(*itens, cls="estrutura"),
        cls="painel objetivo",
    )


# Onde cada estrutura aparece no painel: a movimentação diz de onde a evidência saiu e onde entrou.
LUGAR_DA_ORIGEM = {Origem.FILA: "fila", Origem.PILHA: "pilha"}
LUGAR_DO_DESTINO = {Destino.CUSTODIA: "custodia", Destino.PILHA: "pilha", Destino.QUARENTENA: "quarentena"}
NOME_NO_CODIGO = {"fila": "fila", "pilha": "pilha", "custodia": "custódia", "quarentena": "quarentena"}

LEGENDA_ESTRUTURAS = (
    ("chegou", "entrou agora", "a evidência que acabou de chegar a esta estrutura"),
    ("saindo", "saiu", "a evidência que acabou de sair; as demais andam uma posição"),
    ("frente", "frente / topo", "a próxima a sair da fila ou da pilha"),
)


@dataclass(frozen=True)
class EfeitoDaJogada:
    """O que destacar após uma ação: a evidência que saiu de um lugar e entrou em outro."""

    evidencia: Evidencia | None = None
    saiu_de: str = ""
    entrou_em: str = ""
    operacao: str = ""

    @classmethod
    def da(cls, jogada: JogadaTriagem | None) -> EfeitoDaJogada:
        mov = jogada.movimentacao if jogada is not None else None
        if mov is None:
            return cls()
        origem, destino = LUGAR_DA_ORIGEM[mov.origem], LUGAR_DO_DESTINO[mov.destino]
        id_ = mov.evidencia.id_evidencia
        if jogada.desfeita:
            remover = "pilha.pop()" if destino == "pilha" else f"{NOME_NO_CODIGO[destino]}.remover_fim()"
            devolver = (f"pilha.push({id_})" if origem == "pilha"
                        else f"fila refeita com {id_} na frente (a fila só insere no fim)")
            return cls(mov.evidencia, destino, origem, f"historico.pop() → {remover} → {devolver}")
        tirar = "fila.dequeue()" if origem == "fila" else "pilha.pop()"
        por = f"pilha.push({id_})" if destino == "pilha" else f"{NOME_NO_CODIGO[destino]}.inserir_fim({id_})"
        return cls(mov.evidencia, origem, destino, f"{tirar} → {por}")

    def chegou(self, lugar: str, evidencia: Evidencia) -> bool:
        return lugar == self.entrou_em and evidencia == self.evidencia

    def saida(self, lugar: str) -> Evidencia | None:
        return self.evidencia if lugar == self.saiu_de else None


def estrutura_animada(lugar: str, evidencias: list[Evidencia], efeito: EfeitoDaJogada):
    """Fila (horizontal, frente à esquerda), pilha (vertical, topo em cima) ou lista duplamente
    ligada (nós ligados por ⇄, cabeça e cauda, ∅ nas pontas). A evidência que chegou surge em
    destaque; a que saiu aparece no lugar de onde saiu e encolhe, e as outras andam uma posição."""
    linear = lugar in ("fila", "pilha")
    itens = []
    for i, e in enumerate(evidencias):
        marcador = ""
        if linear and i == 0:
            marcador = "frente" if lugar == "fila" else "topo"
        elif not linear and (i == 0 or i == len(evidencias) - 1):
            marcador = " / ".join(m for m, sim in (("cabeça", i == 0), ("cauda", i == len(evidencias) - 1)) if sim)
        cartao_ft = cartao(e, frente=linear and i == 0)
        classes = "item" + (" chegou" if efeito.chegou(lugar, e) else "")
        itens.append(Div(Span(marcador, cls="marcador") if marcador else "", cartao_ft, cls=classes,
                         data_flip=f"evidencia:{e.id_evidencia}"))
    saida = efeito.saida(lugar)
    if saida is not None:
        # "com-destino": com JavaScript, a própria evidência voa até o destino e o fantasma só abre espaço
        fantasma = Div(Span("saiu", cls="marcador"), cartao(saida), cls="item saindo com-destino", aria_hidden="true")
        # fila e pilha perdem o item da frente/topo; a lista, no Desfazer, perde a cauda
        itens.insert(0 if linear else len(itens), fantasma)
    if not evidencias and saida is None:
        return Span("vazia", cls="vazio")
    if not evidencias:  # o último item acabou de sair: a estrutura ficou vazia
        itens.append(Span("vazia", cls="vazio"))
    if lugar == "pilha":
        return Div(*itens, cls="estrutura animada pilha")
    if lugar == "fila":
        return Div(*_intercalar(itens, Span("←", cls="seta")), cls="estrutura animada fila")
    nulo = Span("∅", cls="nulo", title="ponteiro vazio")
    return Div(nulo, Span("⇄", cls="seta"), *_intercalar(itens, Span("⇄", cls="seta", title="próximo / anterior")),
               Span("⇄", cls="seta"), nulo, cls="estrutura animada lista")


def _intercalar(itens, separador):
    resultado = []
    for i, item in enumerate(itens):
        if i:
            resultado.append(separador)
        resultado.append(item)
    return resultado


def legenda_estruturas():
    return Ul(*[Li(Span(nome, cls=f"amostra-estrutura {classe}"), " ", explicacao)
                for classe, nome, explicacao in LEGENDA_ESTRUTURAS], cls="legenda-avl")


def painel_triagem(triagem: Triagem, url: str, jogada: JogadaTriagem | None = None):
    """Estruturas com as ações de cada uma ao lado. Todas as ações ficam disponíveis: uma ação
    proibida é recusada com a explicação da regra, o que faz parte do aprendizado. A cada ação, as
    estruturas são redesenhadas com a movimentação destacada (como o cofre da Fase 4)."""
    efeito = EfeitoDaJogada.da(jogada)
    return Div(
        custodia_esperada(triagem),
        Div(legenda_estruturas(),
            P(Span("Última operação: ", cls="apagado"), Code(efeito.operacao), cls="operacao")
            if efeito.operacao else P("A cada ação, as estruturas são redesenhadas com a evidência movida em "
                                      "destaque.", cls="apagado operacao"),
            cls="painel legenda-estruturas"),
        Div(
            Div(
                H3("Fila de entrada (frente → fim)"),
                estrutura_animada("fila", list(triagem.fila), efeito),
                Div(
                    acao("Aceitar na custódia", url, acao="aceitar_da_fila"),
                    acao("Guardar na pilha", url, acao="guardar_na_pilha"),
                    acao("Enviar à quarentena", url, acao="quarentena_da_fila"),
                    cls="acoes-painel",
                    aria_label="Ações sobre a frente da fila",
                ),
                cls="painel",
            ),
            Div(
                H3("Pilha temporária (topo em cima)"),
                estrutura_animada("pilha", list(triagem.pilha), efeito),
                Div(
                    acao("Aceitar topo na custódia", url, acao="aceitar_da_pilha"),
                    acao("Enviar topo à quarentena", url, acao="quarentena_da_pilha"),
                    cls="acoes-painel",
                    aria_label="Ações sobre o topo da pilha",
                ),
                cls="painel",
            ),
            cls="colunas",
        ),
        Div(
            Div(H3("Lista de custódia"),
                P("Lista duplamente ligada: cada nó aponta para o anterior e para o próximo (⇄).",
                  cls="apagado dica"),
                estrutura_animada("custodia", list(triagem.custodia), efeito), cls="painel"),
            Div(H3("Quarentena"), P("Também uma lista duplamente ligada.", cls="apagado dica"),
                estrutura_animada("quarentena", list(triagem.quarentena), efeito), cls="painel"),
            cls="colunas",
        ),
        Div(acao(f"↶ Desfazer última ação ({len(triagem.historico)})", url, classe="discreto", acao="desfazer"),
            cls="barra-desfazer"),
    )


def resultado_triagem(jogada: JogadaTriagem | None):
    if jogada is None:
        return ""
    return Div(resultado(jogada.acao), mensagem(jogada.impasse, "alerta") if jogada.impasse else "")


# --- Mapa --------------------------------------------------------------------------------------


def painel_mapa(navegacao: NavegacaoNoMapa, url_mover: str, url_desfazer: str, mostrar_pistas: bool):
    """Mapa à esquerda; à direita, o estado atual, os movimentos possíveis e o caminho."""
    estado = navegacao.estado
    grafo = navegacao.grafo
    vizinhos = [] if navegacao.chegou else grafo.vizinhos(estado.posicao)
    portas = ", ".join(sorted(navegacao.portas_liberadas)) or "nenhuma"
    return Div(
        desenhar_mapa(navegacao, url_mover, mostrar_pistas),
        Div(
            Div(
                H3("Estado atual"),
                tabela(
                    ("Componente", "Valor"),
                    [
                        ("Posição", f"{estado.posicao} — {grafo.vertice(estado.posicao).nome}"),
                        ("Pistas", ", ".join(nome_da_pista(p) for p in sorted(estado.pistas)) or "nenhuma"),
                        ("Portas liberadas", portas),
                        ("Créditos", f"{estado.creditos} restantes ({navegacao.creditos_gastos} gastos)"),
                    ],
                ),
                cls="painel",
            ),
            Div(
                H3("Mover para"),
                P("Clique num sistema vizinho no mapa ou use os botões.", cls="apagado dica"),
                Div(*[acao(f"{v} · {grafo.vertice(v).nome}", url_mover, destino=v) for v in vizinhos],
                    cls="lista-movimentos")
                if vizinhos else Span("Nenhum movimento disponível.", cls="vazio"),
                H3("Caminho"),
                P(" → ".join(navegacao.caminho), cls="mono"),
                acao("↶ Desfazer movimento", url_desfazer, classe="discreto"),
                cls="painel",
            ),
            cls="lateral",
        ),
        cls="layout-mapa",
    )


def resultado_mapa(jogada: JogadaMapa | None):
    if jogada is None:
        return ""
    return Div(
        resultado(jogada.acao),
        mensagem(jogada.aviso, "alerta") if jogada.aviso else "",
        mensagem(jogada.impasse, "alerta") if jogada.impasse else "",
    )


# --- Solver ------------------------------------------------------------------------------------


FRONTEIRA_DA_BUSCA = {"bfs": "fila", "dfs": "profundidade", "a*": "fila de prioridade"}


def tabela_solver(comparacao: ComparacaoSolver):
    """Métricas de BFS, DFS e A* (RF10), em ordem de estados explorados (Merge Sort)."""
    linhas = []
    for r in comparacao.por_estados_explorados():
        linhas.append((
            r.algoritmo.upper(),
            "sim" if r.encontrou else "não",
            " → ".join([comparacao.cenario.inicial.posicao, *r.acoes]) if r.encontrou else "—",
            r.custo if r.encontrou else "—",
            r.estados_explorados,
            f"{r.max_fronteira} ({FRONTEIRA_DA_BUSCA[r.algoritmo]})",
            f"{r.tempo_ms:.2f} ms",
            r.altura_avl,
            r.rotacoes,
            r.repetidos,
        ))
    cabecalho = ("Busca", "Achou", "Caminho", "Custo", "Estados explorados", "Máx. fronteira",
                 "Tempo", "Altura AVL", "Rotações", "Repetidos")
    return tabela(cabecalho, linhas)
