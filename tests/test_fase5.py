"""Testes da Fase 5 e do solver. Regras em docs/02-regras.md, seções 5.1–5.6."""

import pytest

from urna.core.gerador import GeradorDeLotes
from urna.core.mapas import laudo
from urna.core.registro import Motivo, Registro, Status
from urna.game.auditoria import AuditoriaDeOrdem, ConferenciaDeRegistros
from urna.game.fase5 import Etapa, Fase5
from urna.game.solver import Cenario, Solver, custo_minimo
from urna.game.triagem import RegrasDeCustodia

AUDITORIA = ("zona", "secao", "timestamp")


# --- Auxiliares: jogam cada etapa corretamente --------------------------------------------------


def triar_corretamente(fase):
    """Estratégia do jogador atento: quarentena para inválidas; aceitar quando for a vez;
    senão, guardar na pilha; depois de cada aceite, conferir o topo da pilha."""
    esperada = [e.id_evidencia for e in RegrasDeCustodia.sequencia_esperada(fase.evidencias)]
    triagem = fase.triagem

    def vez_de(evidencia):
        return len(triagem.custodia) < len(esperada) and evidencia.id_evidencia == esperada[len(triagem.custodia)]

    while not triagem.fila.is_empty():
        frente = triagem.fila.peek()
        if not frente.assinatura_valida:
            assert fase.triar("quarentena_da_fila").acao.ok
        elif vez_de(frente):
            assert fase.triar("aceitar_da_fila").acao.ok
        else:
            assert fase.triar("guardar_na_pilha").acao.ok
        while not triagem.pilha.is_empty() and vez_de(triagem.pilha.peek()):
            assert fase.triar("aceitar_da_pilha").acao.ok


def jogar_ate_o_mapa(seed=7, zona=2):
    fase = Fase5(seed)
    assert fase.escolher_zona(zona).ok
    assert fase.ordenar(AUDITORIA, "merge").aprovada
    triar_corretamente(fase)
    assert fase.etapa is Etapa.MAPA
    return fase


def jogar_completo(seed=7, zona=2):
    fase = jogar_ate_o_mapa(seed, zona)
    rota = Solver().resolver(fase.cenario).bfs.acoes
    for destino in rota:
        assert fase.mover(destino).acao.ok
    return fase


# --- Gerador e conferência ---------------------------------------------------------------------


def test_lote_da_zona_tem_as_divergencias_controladas():
    lote = GeradorDeLotes(3).gerar_lote_de_zona(2, tamanho=10, opcoes_inexistentes=3, duplicados=1)
    assert len(lote) == 10 and {r.zona for r in lote} == {2}
    motivos = ConferenciaDeRegistros().classificar(lote)
    assert motivos.count(Motivo.OPCAO_INEXISTENTE) == 3
    assert motivos.count(Motivo.ID_DUPLICADO) == 1


def test_lote_da_zona_e_reproduzivel_e_varia_com_a_tentativa():
    g = GeradorDeLotes(3)
    assert g.gerar_lote_de_zona(1) == g.gerar_lote_de_zona(1)
    assert g.gerar_lote_de_zona(1) != g.gerar_lote_de_zona(1, tentativa=1)


@pytest.mark.parametrize("zona", [0, 4])
def test_zona_invalida_no_gerador(zona):
    with pytest.raises(ValueError):
        GeradorDeLotes(1).gerar_lote_de_zona(zona)


def test_conferencia_identifica_copia_pelo_horario_posterior():
    original = Registro("VR-0001", 1, 1, 3, 1000)
    copia = Registro("VR-0001", 1, 1, 3, 1050)
    corrompido = Registro("VR-0002", 1, 2, 7, 900)
    correto = Registro("VR-0003", 1, 2, 5, 950)
    registros = [copia, original, corrompido, correto]
    conferencia = ConferenciaDeRegistros()
    assert conferencia.classificar(registros) == [Motivo.ID_DUPLICADO, None, Motivo.OPCAO_INEXISTENTE, None]
    conferencia.conferir(registros)
    assert [r.status for r in registros] == [Status.DIVERGENTE, Status.CONFERIDO, Status.DIVERGENTE, Status.CONFERIDO]
    assert conferencia.verificar(registros).ok
    correto.status = Status.DIVERGENTE  # marcação errada
    assert not conferencia.verificar(registros).ok


def test_v1_preserva_duplicata_legitima():
    a, a2, b = Registro("VR-0001", 1, 1, 1, 10), Registro("VR-0001", 1, 1, 1, 20), Registro("VR-0002", 1, 1, 1, 30)
    auditoria = AuditoriaDeOrdem()
    assert auditoria.validar_integridade([a, a2, b], [b, a2, a])
    assert not auditoria.validar_integridade([a, a2, b], [a, b])
    assert not auditoria.validar_integridade([a, b], [a, a2, b])


# --- Pipeline ------------------------------------------------------------------------------------


def test_zona_invalida_e_lote_unico():
    fase = Fase5(1)
    assert not fase.escolher_zona(4).ok
    assert fase.escolher_zona(1).ok
    assert not fase.escolher_zona(2).ok


def test_acoes_fora_da_etapa_sao_recusadas():
    fase = Fase5(1)
    assert not fase.ordenar(AUDITORIA, "merge").acao.ok
    assert not fase.triar("aceitar_da_fila").acao.ok
    assert not fase.mover("RO").acao.ok
    assert not fase.desfazer_movimento().acao.ok


def test_organizacao_incorreta_nao_avanca():
    fase = Fase5(1)
    fase.escolher_zona(1)
    assert not fase.ordenar(("timestamp",), "bubble").aprovada
    assert fase.etapa is Etapa.ORGANIZACAO
    assert all(r.status is Status.PENDENTE for r in fase.organizador.lista)


def test_organizacao_correta_confere_e_gera_evidencias():
    fase = Fase5(1)
    fase.escolher_zona(1)
    fase.ordenar(AUDITORIA, "bubble")
    assert fase.etapa is Etapa.TRIAGEM
    divergentes = [r for r in fase.organizador.lista if r.status is Status.DIVERGENTE]
    assert len(divergentes) == len(fase.evidencias) == 4
    assert [e.id_registro for e in fase.evidencias] == [r.id_registro for r in divergentes]
    assert sum(not e.assinatura_valida for e in fase.evidencias) == 1


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("zona", [1, 2, 3])
def test_toda_seed_e_zona_tem_triagem_jogavel(seed, zona):
    fase = Fase5(seed)
    fase.escolher_zona(zona)
    fase.ordenar(AUDITORIA, "merge")
    assert RegrasDeCustodia.e_jogavel(fase.evidencias)
    triar_corretamente(fase)
    assert fase.etapa is Etapa.MAPA


def test_laudos_exigidos_vem_da_custodia():
    fase = jogar_ate_o_mapa()
    secoes = sorted({e.secao for e in fase.evidencias if e.assinatura_valida})
    assert fase.secoes_exigidas == secoes
    assert fase.cenario.grafo.vertice("F").exige == {laudo(s) for s in secoes}


def test_creditos_sao_o_minimo_mais_folga():
    fase = jogar_ate_o_mapa()
    assert fase.navegacao.estado.creditos == custo_minimo(fase.cenario.grafo) + 2


def test_fase_completa_gera_relatorio_consistente_e_selo():
    fase = jogar_completo()
    r = fase.relatorio
    assert fase.etapa is Etapa.CONCLUIDA and fase.selo
    assert r.consistente and r.veredito == "Trilha consistente"
    assert list(r.verificacoes) == ["C1", "C2", "C3", "C4", "C5", "C6"]
    assert r.conferidos + sum(r.divergentes_por_motivo.values()) == r.total == 10
    assert list(r.totais_por_opcao) == [1, 2, 3, 4, 5]  # ordem do código, sem ranking
    assert sum(r.totais_por_opcao.values()) == r.conferidos
    assert [e.horario_lacre for e in r.quarentena] == sorted(e.horario_lacre for e in r.quarentena)
    assert r.caminho[0] == "A" and r.caminho[-1] == "F"
    assert r.solver.bfs.encontrou and r.solver.dfs.encontrou


def test_reiniciar_volta_a_selecao_do_lote():
    fase = jogar_completo()
    fase.reiniciar()
    assert fase.etapa is Etapa.LOTE and not fase.selo and fase.relatorio is None


# --- Solver --------------------------------------------------------------------------------------


def test_cenario1_bfs_mais_curta_que_ou_igual_a_dfs():
    comparacao = Solver().resolver(Cenario.mapa_da_fase3())
    assert comparacao.bfs.custo == 5
    assert comparacao.dfs.custo >= comparacao.bfs.custo


@pytest.mark.parametrize("secoes, minimo", [({2}, 6), ({1, 3}, 8), ({1, 2, 3, 4}, 10)], ids=["2a", "2b", "2c"])
def test_variacoes_do_cenario2(secoes, minimo):
    cenario = Cenario.mapa_da_fase5(secoes)
    assert cenario.inicial.creditos == minimo + 2
    comparacao = Solver().resolver(cenario)
    assert comparacao.bfs.custo == minimo
    assert Solver.validar_rota(cenario, ["A", *comparacao.dfs.acoes]).ok
    estados = [r.estados_explorados for r in comparacao.por_estados_explorados()]
    assert estados == sorted(estados)


def test_mais_condicoes_mais_estados():
    """Efeito das condições adicionais (seção 9.1): mais laudos exigidos, mais estados."""
    explorados = [Solver().resolver(Cenario.mapa_da_fase5(s)).bfs.estados_explorados for s in ({2}, {1, 3}, {1, 2, 3, 4})]
    assert explorados == sorted(explorados)


@pytest.mark.parametrize(
    "caminho, trecho",
    [
        (["A", "RO", "H", "RL", "F"], "Rota inválida"),
        (["B", "A"], "deve começar"),
        (["A", "RO"], "não termina"),
    ],
)
def test_validar_rota_recusa(caminho, trecho):
    assert trecho in Solver.validar_rota(Cenario.mapa_da_fase5({1}), caminho).mensagem


# --- Escolha do lote (resumo do desafio) -----------------------------------------------------------


def test_lotes_disponiveis_mostram_o_desafio_de_cada_zona():
    fase = Fase5(42)
    lotes = fase.lotes_disponiveis()
    assert sorted(r.zona for r in lotes) == [1, 2, 3]
    assert [len(r.secoes_com_laudo) for r in lotes] == sorted(len(r.secoes_com_laudo) for r in lotes)
    assert fase.etapa is Etapa.LOTE  # consultar não escolhe nada


def test_resumo_do_lote_corresponde_ao_que_a_partida_exige():
    """Seções e custo mínimo anunciados no cartão são os que o mapa da fase de fato exige."""
    for resumo in Fase5(42).lotes_disponiveis():
        fase = Fase5(42)
        fase.escolher_zona(resumo.zona)
        validas = sorted({e.secao for e in fase._evidencias_de(fase.organizador.lista) if e.assinatura_valida})
        assert validas == resumo.secoes_com_laudo
        cenario = Cenario.mapa_da_fase5(resumo.secoes_com_laudo)
        assert cenario.inicial.creditos == resumo.custo_minimo + Solver.FOLGA_DE_CREDITOS
