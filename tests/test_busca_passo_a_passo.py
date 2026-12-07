"""Busca passo a passo (bônus, seção 18): quadros da árvore de busca, da fila e da pilha."""

import pytest

from urna.game.busca_passo_a_passo import BuscaPassoAPasso
from urna.game.solver import Cenario, Solver

CENARIOS = [(), (1,), (1, 3, 4)]


@pytest.fixture(params=[(s, a) for s in CENARIOS for a in ("bfs", "dfs", "aestrela")], ids=str)
def busca(request):
    secoes, algoritmo = request.param
    return BuscaPassoAPasso(Cenario.pelas_secoes(secoes), algoritmo)


def test_quadro_inicial_tem_so_a_raiz(busca):
    q = busca.quadro(0)
    assert len(q.arvore) == 1 and q.novos == q.arvore and q.atual is None
    assert q.fronteira == [busca.cenario.inicial]


def test_ultimo_quadro_tem_a_arvore_inteira_e_a_solucao(busca):
    q = busca.quadro(busca.total)
    r = busca.resultado
    assert q.terminou and q.arvore == r.arvore
    assert [no.estado for no in q.solucao] == [estado for _, estado in r.caminho]


def test_arvore_cresce_passo_a_passo_sem_perder_nos(busca):
    anterior = busca.quadro(0)
    for k in range(1, busca.total + 1):
        q = busca.quadro(k)
        assert q.arvore[: len(anterior.arvore)] == anterior.arvore
        assert q.arvore == anterior.arvore + q.novos
        assert all(no.pai in q.arvore for no in q.novos)  # todo nó novo pendura em um nó já desenhado
        assert q.atual in q.arvore and not q.solucao or k == busca.total
        anterior = q


def test_atual_segue_a_ordem_de_visita(busca):
    atuais = [busca.quadro(k).atual.estado for k in range(1, busca.total + 1)]
    assert atuais == busca.resultado.ordem_visita


def test_fronteira_da_bfs_e_a_fila_e_da_dfs_e_o_caminho_ate_o_atual(busca):
    for k in range(1, busca.total + 1):
        q = busca.quadro(k)
        if busca.algoritmo == "dfs":
            assert q.fronteira == [estado for _, estado in q.atual.caminho()]
        else:
            na_arvore = {no.estado for no in q.arvore}
            assert set(q.fronteira) <= na_arvore and q.atual.estado not in q.fronteira


def test_fronteira_do_a_estrela_sai_em_ordem_de_nota():
    busca = BuscaPassoAPasso(Cenario.pelas_secoes((1, 4)), "aestrela")
    for k in range(1, busca.total + 1):
        notas = [sum(busca.nota(e)) for e in busca.quadro(k).fronteira]
        assert notas == sorted(notas)
    g, h = busca.nota(busca.cenario.inicial)
    assert g == 0 and 0 < h <= busca.resultado.custo  # estimativa inicial: informativa, sem exagerar


def test_passo_fora_do_intervalo_e_limitado(busca):
    assert busca.quadro(-3).passo == 0
    assert busca.quadro(busca.total + 10).passo == busca.total


def test_resultado_igual_ao_do_solver():
    cenario = Cenario.pelas_secoes((1, 4))
    solver = Solver().resolver(cenario)
    for algoritmo, esperado in (("bfs", solver.bfs), ("dfs", solver.dfs), ("aestrela", solver.aestrela)):
        r = BuscaPassoAPasso(cenario, algoritmo).resultado
        assert (r.caminho, r.ordem_visita) == (esperado.caminho, esperado.ordem_visita)


def test_cenario_recriado_pelas_secoes():
    assert Cenario.pelas_secoes(()).nome == Cenario.mapa_da_fase3().nome
    c = Cenario.pelas_secoes([4, 1])
    esperado = Cenario.mapa_da_fase5([1, 4])
    assert (c.secoes, c.nome, c.inicial) == ((1, 4), esperado.nome, esperado.inicial)


def test_algoritmo_desconhecido():
    with pytest.raises(ValueError):
        BuscaPassoAPasso(Cenario.mapa_da_fase3(), "a*")
