"""Tela da Fase 4 em três etapas: montar a chave (com o mapa e a prévia das situações parecidas),
acompanhar a exploração da ÍRIS com a árvore AVL a cada passo e consultar o cofre."""

from __future__ import annotations

from fasthtml.common import (
    H2,
    H3,
    APIRouter,
    B,
    Button,
    Code,
    Div,
    Input,
    Label,
    Li,
    Ol,
    Option,
    P,
    Select,
    Span,
    Ul,
)

from urna.core.busca import PassoDeBusca
from urna.core.cofre import Classificacao
from urna.core.estado import Estado
from urna.core.mapas import AUTENTICACAO, DESTINO, SEQUENCIA
from urna.game.fase4 import Comparacao, ConsultaAoCofre, Fase4
from urna.game.jogo import Jogo
from urna.game.navegacao import NavegacaoNoMapa
from urna.web.avl_svg import desenhar_avl, rotulo_balanceamento, rotulo_curto
from urna.web.telas.busca import estrutura, item, reproducao
from urna.web.componentes import (
    acao,
    expansivel,
    formatar_chave,
    formatar_estado,
    formulario,
    iris,
    mensagem,
    nome_da_pista,
    pagina,
    resultado,
    titulo_da_fase,
)
from urna.web.mapa_svg import desenhar_mapa
from urna.web.narrativa import ABERTURAS_DAS_FASES
from urna.web.paineis import tabela
from urna.web.sessao import com_fase, jogos
from urna.web.telas.fases_1_a_3 import selo_ou_nada

rotas = APIRouter()

EXPLICACOES = {
    "posicao": "o sistema onde a ÍRIS está",
    "pistas": "as credenciais que ela já carrega",
    "creditos": "quantas travessias ela ainda pode fazer",
    "portas": "os sistemas com porta que ela já pode entrar",
}

LEGENDA = (
    ("novo", "novo", "chave que não estava no cofre: a situação é guardada e será explorada"),
    ("repetido", "repetido", "a chave já estava no cofre, com a mesma situação: pular é correto"),
    ("colisao", "colisão", ("a chave já estava no cofre, mas com outra situação: a chave está "
                            "incompleta e a ÍRIS pulou uma situação que deveria explorar")),
    ("rotacao", "rotação", "nó desbalanceado (FB fora de −1 a +1) que foi rotacionado neste passo"),
)


def tela_fase4(jogo: Jogo, aviso=None, consulta=None):
    fase = jogo.fase4
    return pagina(
        "Fase 4",
        titulo_da_fase(4),
        iris(*ABERTURAS_DAS_FASES[4]),
        quadro_objetivo(fase),
        H2("1. Monte a chave"),
        montagem_da_chave(fase),
        resultado(aviso),
        exploracao(fase) if fase.exploracao else "",
        consultas(fase, consulta) if fase.exploracao_bem_sucedida else "",
        selo_ou_nada(jogo, 4),
        jogo=jogo,
    )


def quadro_objetivo(fase: Fase4):
    """As duas exigências do selo, marcadas conforme o jogador as cumpre."""
    itens = [
        Li(Span("✓" if feito else str(i), cls="marcador"), texto, cls="feita" if feito else None)
        for i, (texto, feito) in enumerate(fase.objetivos, start=1)
    ]
    return Div(
        H3("Objetivo da fase"),
        Ol(*itens, cls="checklist"),
        P("A rota existe (você a percorreu na Fase 3). O desafio é a chave: ela precisa distinguir "
          "situações que permitem ações diferentes.", cls="dica apagado"),
        cls="painel objetivo",
    )


# --- 1. Chave: componentes, prévia e mapa ------------------------------------------------------


def montagem_da_chave(fase: Fase4):
    marcados = fase.componentes or ()
    caixas = [
        Label(Input(type="checkbox", name="componentes", value=c, checked=c in marcados),
              Span(B(rotulo), Span(f" — {EXPLICACOES[c]}", cls="apagado")), cls="marcar componente")
        for c, rotulo in Fase4.COMPONENTES.items()
    ]
    escolha = formulario(
        "/fase4/explorar",
        H3("O que entra na chave?"),
        # A cada marcação, o htmx pede ao servidor a prévia redesenhada (rota /fase4/comparar).
        Div(*caixas, cls="componentes-chave", hx_post="/fase4/comparar", hx_trigger="change",
            hx_target="#comparador", hx_swap="outerHTML", hx_include="closest form"),
        comparador(fase, marcados),
        Button("Explorar com esta chave", cls="principal"),
    )
    mapa = Div(
        H3("O mapa que a ÍRIS vai percorrer"),
        desenhar_mapa(NavegacaoNoMapa(fase.grafo, fase.inicial, DESTINO), "", mostrar_pistas=True, clicavel=False),
        P("Mapa da Fase 3. A ÍRIS parte de A com 6 créditos; cada canal custa 1. F exige a "
          "credencial de autenticação (em D) e G exige o registro de sequência (em E).",
          cls="apagado dica"),
        cls="painel",
    )
    return Div(Div(escolha, cls="painel"), mapa, cls="layout-chave")


def comparador(fase: Fase4, componentes: tuple[str, ...]):
    """Prévia da chave: situações parecidas do mapa, a chave de cada uma e se elas se confundem."""
    comparacoes = fase.comparar(componentes)
    if isinstance(comparacoes, list):
        pares = [par_de_situacoes(fase, c) for c in comparacoes]
    else:
        pares = [par_de_situacoes(fase, Comparacao(a, b, (), (), dif))
                 for a, b, dif in Fase4.SITUACOES_PARECIDAS]
        pares.insert(0, P("Marque ao menos um componente para ver a chave de cada situação.", cls="apagado"))
    return Div(
        P(B("Prévia: "), "situações reais do mapa que permitem ações diferentes. Com a sua chave, "
          "elas ficam com chaves diferentes?"),
        *pares,
        id="comparador",
        cls="comparador",
    )


def par_de_situacoes(fase: Fase4, c: Comparacao):
    sem_chave = c.chave_a == ()
    linhas = [
        Div(Span(maiuscula(onde_esta(fase, e))), Span("" if sem_chave else f"→ chave {formatar_chave(k)}", cls="mono"),
            cls="situacao")
        for e, k in ((c.a, c.chave_a), (c.b, c.chave_b))
    ]
    if sem_chave:
        veredito, classe = "", "par"
    elif c.mesma_chave:
        veredito = mensagem("Mesma chave: a ÍRIS pularia a segunda situação, achando que já esteve nela.", "erro")
        classe = "par igual"
    else:
        veredito = mensagem("Chaves diferentes: a ÍRIS trata as duas como situações distintas.", "ok")
        classe = "par diferente"
    return Div(*linhas, P(Span("Por que são diferentes: ", cls="forte"), c.diferenca, cls="dica"), veredito, cls=classe)


def onde_esta(fase: Fase4, e: Estado) -> str:
    """Situação em palavras: "em H (Nó de Retransmissão Central), sem pistas, 2 créditos"."""
    pistas = "com " + " e ".join(nome_da_pista(p) for p in sorted(e.pistas)) if e.pistas else "sem pistas"
    creditos = f"{e.creditos} crédito{'' if e.creditos == 1 else 's'}"
    return f"em {e.posicao} ({fase.grafo.vertice(e.posicao).nome}), {pistas}, {creditos}"


def maiuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


# --- 2. Exploração passo a passo ---------------------------------------------------------------


def exploracao(fase: Fase4):
    r = fase.exploracao
    k, total = fase.passos_exibidos, len(r.passos)
    controles = Div(
        Div(acao("Próximo passo", "/fase4/passo", classe="principal"), data_proximo="1", cls="envolve")
        if not fase.terminou else "",
        acao("Executar tudo", "/fase4/tudo") if not fase.terminou else "",
        *(reproducao() if not fase.terminou else []),
        Span(f"passo {k} de {total}", cls="apagado mono"),
        cls="controles",
    )
    exibidos = r.passos[:k]
    gerados = [g for p in exibidos for g in p.gerados]
    contagem = {c: sum(1 for g in gerados if g.classificacao is c) for c in Classificacao}
    contadores = tabela(
        ("No cofre", "Repetidos", "Colisões", "Passos"),
        [(1 + contagem[Classificacao.NOVO], contagem[Classificacao.REPETIDO], contagem[Classificacao.COLISAO], k)],
    )
    return Div(
        H2("2. Acompanhe a exploração da ÍRIS"),
        P("A cada passo, a ÍRIS tira a próxima situação da fila, tenta ir a cada vizinho e procura a "
          "chave de cada situação nova no cofre. A fila faz a busca avançar em largura (BFS): primeiro "
          "tudo a 1 travessia de A, depois a 2, e assim por diante.", cls="apagado"),
        controles,
        Div(contadores, legenda(), cls="contadores-legenda"),
        cofre_do_passo(fase),
        passo(exibidos[-1], k, fase) if exibidos
        else P("Clique em Próximo passo: a ÍRIS sai de A e tenta ir a cada vizinho.", cls="apagado"),
        final(fase) if fase.terminou else "",
        id="exploracao", data_player="exploracao",
    )


def legenda():
    return Ul(*[Li(Span(nome, cls=f"amostra {classe}"), " ", explicacao) for classe, nome, explicacao in LEGENDA],
              cls="legenda-avl")


def cofre_do_passo(fase: Fase4):
    """A AVL como estava depois do passo exibido, com o que o cofre respondeu nesse passo."""
    cofre = fase.cofre_no_passo()
    k = fase.passos_exibidos
    titulo = "O cofre antes do primeiro passo: só a situação inicial" if k == 0 else f"O cofre após o passo {k}"
    rotacoes = [P(f"Rotação {e.tipo} no nó {formatar_chave(e.chave)}", cls="mono rotacao-feita")
                for e in cofre.rotacoes]
    return Div(
        H3(titulo),
        como_ler_um_no(cofre.arvore, fase.componentes),
        Div(desenhar_avl(cofre.arvore, cofre.respostas, {e.chave for e in cofre.rotacoes}), cls="avl-rolavel"),
        *rotacoes,
        cls="painel cofre", id="cofre",
    )


def como_ler_um_no(exemplo, componentes: tuple[str, ...]):
    """Legenda das siglas dos nós, explicando parte por parte a chave do nó do topo da árvore."""
    significados = {
        "posicao": lambda v: f"posição: a ÍRIS está no sistema {v}",
        "pistas": lambda v: "pistas: a = autenticação, s = sequência, ∅ = nenhuma",
        "creditos": lambda v: f"créditos restantes: {v}",
        "portas": lambda v: "portas liberadas: F e/ou G; ∅ = nenhuma",
    }
    partes = [Li(Code(rotulo_curto((valor,))), " ", significados[c](valor))
              for c, valor in zip(componentes, exemplo.chave)]
    partes.append(Li(Code(rotulo_balanceamento(exemplo)), " ",
                     f"altura do nó ({exemplo.altura}; uma folha tem altura 1) e fator de balanceamento "
                     f"({exemplo.fator_balanceamento:+d}) = altura da esquerda − altura da direita. "
                     "Na AVL, ele fica sempre entre −1 e +1."))
    return Div(
        Div(Span("Como ler um nó", cls="forte"),
            Div(Span(rotulo_curto(exemplo.chave), cls="no-exemplo-chave"),
                Span(rotulo_balanceamento(exemplo), cls="no-exemplo-balanco"), cls="no-exemplo")),
        Div(P(f"O nó do topo, {rotulo_curto(exemplo.chave)}, é a chave {formatar_chave(exemplo.chave)}:",
              cls="dica"),
            Ul(*partes, cls="partes-do-no"),
            P("Passe o mouse sobre um nó para ver a chave completa.", cls="apagado dica")),
        cls="como-ler",
    )


def passo(p: PassoDeBusca, k: int, fase: Fase4):
    linhas, classes = [], []
    for g in p.gerados:
        linhas.append((g.no.acao, formatar_estado(g.no.estado), formatar_chave(g.chave), g.classificacao.value))
        classes.append("destaque" if g.classificacao is Classificacao.COLISAO else "")
    novos = {g.no.estado for g in p.gerados if g.classificacao is Classificacao.NOVO}
    fila = [item(e, "frente" if i == 0 else "", chegou=e in novos) for i, e in enumerate(p.fronteira)]
    fila.insert(0, item(p.no.estado, "saiu", saindo=True))
    return Div(
        H3(f"Passo {k}: a ÍRIS está {onde_esta(fase, p.no.estado)} e tenta ir a cada vizinho"),
        tabela(("Vai para", "Situação nova", "Chave", "Resposta do cofre"), linhas, classes) if linhas
        else P("Nenhum movimento possível a partir daqui.", cls="apagado"),
        Div(H3("A fila da BFS (frente → fim)"), estrutura(fila, "fila"), cls="fronteira-busca"),
    )


def final(fase: Fase4):
    r = fase.exploracao
    eventos = r.cofre.arvore.eventos
    return Div(
        iris(fase.fala_da_iris()),
        tabela(
            ("Rota", "Estados no cofre", "Altura da AVL", "Rotações", "Repetidos", "Colisões"),
            [(" → ".join(["A", *r.acoes]) if r.encontrou else "não encontrada", r.cofre.inseridos,
              r.altura_avl, r.rotacoes, r.repetidos, r.colisoes)],
        ),
        expansivel(
            "Registro de rotações",
            *[Div(P(f"{i}. Rotação {e.tipo} no nó {formatar_chave(e.chave)}", cls="mono"),
                  Div(Div(P("Antes", cls="apagado"), Div(desenhar_avl(e.antes, rotacionados={e.chave}), cls="avl-rolavel")),
                      Div(P("Depois", cls="apagado"), Div(desenhar_avl(e.depois), cls="avl-rolavel")), cls="colunas"))
              for i, e in enumerate(eventos, start=1)],
            detalhe=f"{len(eventos)} rotações, com a subárvore antes e depois de cada uma",
        ),
    )


# --- 3. Consultas ao cofre ---------------------------------------------------------------------


def consultas(fase: Fase4, consulta: ConsultaAoCofre | None):
    sistemas = [Option(f"{v.id} · {v.nome}", value=v.id) for v in fase.grafo.vertices()]
    pistas = [Label(Input(type="checkbox", name="pistas", value=p), nome_da_pista(p), cls="marcar")
              for p in (AUTENTICACAO, SEQUENCIA)]
    feitas = [
        ("Estado visitado (encontrado)", "✓" if fase.consultou_existente else "pendente"),
        ("Estado nunca visitado (não encontrado)", "✓" if fase.consultou_inexistente else "pendente"),
    ]
    return Div(
        H2("3. Consulte o cofre"),
        P("Monte uma situação e peça ao cofre para procurá-la. Um estado visitado é qualquer nó da "
          "árvore acima; um nunca visitado é uma combinação que não aparece nela.", cls="apagado"),
        formulario(
            "/fase4/consultar",
            Div(
                Label("Posição", Select(*sistemas, name="posicao")),
                *pistas,
                Label("Créditos", Input(type="number", name="creditos", value=6, min=0, max=6)),
                Button("Buscar no cofre", cls="principal"),
                cls="linha-form",
            ),
        ),
        resultado_consulta(fase, consulta) if consulta else "",
        tabela(("Consulta exigida", "Situação"), feitas),
    )


def resultado_consulta(fase: Fase4, c: ConsultaAoCofre):
    caminho = " → ".join(formatar_chave(ch) for ch in c.caminho) or "(árvore vazia)"
    texto = f"{formatar_estado(c.estado)}: {'encontrado' if c.encontrado else 'não encontrado'}"
    return Div(
        mensagem(texto, "ok" if c.encontrado else "alerta"),
        P(Span("Caminho na árvore: ", cls="apagado"), Span(caminho, cls="mono")),
        Div(
            Div(desenhar_avl(fase.exploracao.cofre.arvore.instantaneo(), caminho=c.caminho,
                             descricao="Caminho da consulta na árvore AVL"), cls="avl-rolavel"),
            P("Em cada nó a busca compara a chave procurada e desce à esquerda (menor) ou à direita "
              "(maior): no máximo uma comparação por nível, O(h) = O(log n).", cls="apagado dica"),
            cls="painel cofre", id="consulta",
        ),
    )


# --- Rotas -------------------------------------------------------------------------------------


@rotas("/fase4")
def get(session):
    return com_fase(session, 4, tela_fase4)


@rotas("/fase4/comparar")
def post(session, componentes: list[str] = None):
    """Prévia redesenhada a cada marcação (htmx); não altera a partida."""
    jogo = jogos.obter(session)
    return comparador(jogo.fase4, tuple(componentes or ())) if jogo else ""


@rotas("/fase4/explorar")
def post(session, componentes: list[str] = None):
    return com_fase(session, 4, lambda jogo: tela_fase4(jogo, jogo.fase4.explorar(tuple(componentes or ()))))


@rotas("/fase4/passo")
def post(session):
    def avancar(jogo: Jogo):
        jogo.fase4.proximo_passo()
        return tela_fase4(jogo)

    return com_fase(session, 4, avancar)


@rotas("/fase4/tudo")
def post(session):
    def tudo(jogo: Jogo):
        jogo.fase4.executar_tudo()
        return tela_fase4(jogo)

    return com_fase(session, 4, tudo)


@rotas("/fase4/consultar")
def post(session, posicao: str = "", pistas: list[str] = None, creditos: int = 0):
    def consultar(jogo: Jogo):
        r = jogo.fase4.consultar(posicao, frozenset(pistas or ()), creditos)
        return tela_fase4(jogo, consulta=r) if isinstance(r, ConsultaAoCofre) else tela_fase4(jogo, aviso=r)

    return com_fase(session, 4, consultar)
