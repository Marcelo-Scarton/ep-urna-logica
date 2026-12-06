"""Painéis de domínio reaproveitados entre as fases: registros e ordenação (Fases 1 e 5),
triagem (Fases 2 e 5), mapa (Fases 3 e 5) e solver (Fase 5 e menu "Resolver")."""

from __future__ import annotations

from fasthtml.common import (
    H3,
    Button,
    Details,
    Div,
    Label,
    Li,
    Option,
    P,
    Pre,
    Select,
    Span,
    Summary,
    Table,
    Tbody,
    Td,
    Th,
    Thead,
    Tr,
    Ul,
)

from urna.core.busca import NoDeBusca, ResultadoExploracao
from urna.core.evidencia import Evidencia
from urna.core.ordenacao import ORDENADORES
from urna.core.registro import Registro, Status
from urna.game.navegacao import JogadaMapa, NavegacaoNoMapa
from urna.game.organizacao import JogadaOrdenacao, OrganizadorDeLote
from urna.game.solver import ComparacaoSolver
from urna.game.triagem import JogadaTriagem, Triagem
from urna.web.componentes import (
    acao,
    expansivel,
    formatar_estado,
    formatar_pistas,
    formulario,
    mensagem,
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


def painel_triagem(triagem: Triagem, url: str):
    """Estruturas com as ações de cada uma ao lado. Todas as ações ficam disponíveis: uma ação
    proibida é recusada com a explicação da regra, o que faz parte do aprendizado."""
    pilha = list(triagem.pilha)  # do topo para a base
    return Div(
        custodia_esperada(triagem),
        Div(
            Div(
                H3("Fila de entrada (frente → fim)"),
                sequencia(list(triagem.fila), destacar_primeira=True),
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
                H3("Pilha temporária (topo ↓)"),
                Div(*[cartao(e, frente=i == 0) for i, e in enumerate(pilha)], cls="estrutura vertical")
                if pilha else Span("vazia", cls="vazio"),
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
            Div(H3("Lista de custódia"), sequencia(list(triagem.custodia)), cls="painel"),
            Div(H3("Quarentena"), sequencia(list(triagem.quarentena), separador="·"), cls="painel"),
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
                        ("Pistas", formatar_pistas(estado.pistas)),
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


def tabela_solver(comparacao: ComparacaoSolver):
    """Métricas de BFS e DFS (RF10), em ordem de estados explorados (Merge Sort)."""
    linhas = []
    for r in comparacao.por_estados_explorados():
        linhas.append((
            r.algoritmo.upper(),
            "sim" if r.encontrou else "não",
            " → ".join([comparacao.cenario.inicial.posicao, *r.acoes]) if r.encontrou else "—",
            r.custo if r.encontrou else "—",
            r.estados_explorados,
            f"{r.max_fronteira} ({'fila' if r.algoritmo == 'bfs' else 'profundidade'})",
            f"{r.tempo_ms:.2f} ms",
            r.altura_avl,
            r.rotacoes,
            r.repetidos,
        ))
    cabecalho = ("Busca", "Achou", "Caminho", "Custo", "Estados explorados", "Máx. fronteira",
                 "Tempo", "Altura AVL", "Rotações", "Repetidos")
    return tabela(cabecalho, linhas)


def arvore_de_busca(r: ResultadoExploracao):
    """Árvore de busca (seção 9.2): cada nó é um estado, ligado ao pai pela ação; o caminho da
    solução fica destacado e aberto."""
    filhos: dict[int, list[NoDeBusca]] = {}
    raiz = None
    for no in r.arvore:
        if no.pai is None:
            raiz = no
        else:
            filhos.setdefault(id(no.pai), []).append(no)

    na_solucao: set[int] = set()
    if r.encontrou:
        final = next(no for no in r.arvore if no.estado == r.caminho[-1][1])
        while final is not None:
            na_solucao.add(id(final))
            final = final.pai

    def item(no: NoDeBusca):
        rotulo = (f"{no.acao} → " if no.acao else "") + formatar_estado(no.estado)
        rotulo_ft = Span(rotulo, cls="solucao" if id(no) in na_solucao else "")
        descendentes = filhos.get(id(no), [])
        if not descendentes:
            return Li(rotulo_ft)
        return Li(Details(Summary(rotulo_ft), Ul(*[item(f) for f in descendentes]), open=id(no) in na_solucao))

    return Div(
        P("Cada linha é um estado: (sistema, pistas, créditos). Clique em um estado para ver os que ele "
          "gerou; o caminho da solução já vem aberto e em destaque.", cls="apagado"),
        Ul(item(raiz)),
        cls="arvore",
    )


def desenho_avl(instantaneo):
    return Pre(instantaneo.desenhar() if instantaneo else "(vazia)")


def arvores_de_busca(comparacao: ComparacaoSolver):
    """As árvores de busca da BFS e da DFS, recolhidas, com o tamanho de cada uma no cabeçalho."""
    return Div(*[
        expansivel(f"Árvore de busca da {r.algoritmo.upper()}", arvore_de_busca(r),
                   detalhe=f"{len(r.arvore)} estados descobertos, {r.estados_explorados} explorados")
        for r in (comparacao.bfs, comparacao.dfs)
    ])
