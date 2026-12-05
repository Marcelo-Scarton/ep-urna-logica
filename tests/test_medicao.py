import pytest

from urna.core.medicao import LinhaMedicao, MedidorDeDesempenho


@pytest.fixture(scope="module")
def linhas():
    return MedidorDeDesempenho(seed=1, tamanhos=(20, 80), repeticoes=3).medir()


def test_uma_linha_por_tamanho_e_algoritmo(linhas):
    assert [(l.tamanho, l.algoritmo) for l in linhas] == [
        (20, "bubble"), (20, "merge"), (20, "quick"),
        (80, "bubble"), (80, "merge"), (80, "quick"),
    ]


def test_tempos_consistentes(linhas):
    for l in linhas:
        assert 0 <= l.tempo_min_ms <= l.tempo_medio_ms <= l.tempo_max_ms


def test_metricas_sao_reproduziveis_pela_seed(linhas):
    outra = MedidorDeDesempenho(seed=1, tamanhos=(20, 80), repeticoes=1).medir()
    metricas = lambda ls: [(l.comparacoes, l.movimentacoes) for l in ls]  # noqa: E731
    assert metricas(linhas) == metricas(outra)


def test_bubble_cresce_quadraticamente_e_merge_quase_linearmente(linhas):
    """n ×4 → Bubble ~×16 comparações; Merge bem menos que isso (n log n)."""
    por = {(l.tamanho, l.algoritmo): l.comparacoes for l in linhas}
    assert por[(80, "bubble")] / por[(20, "bubble")] > 10
    assert por[(80, "merge")] / por[(20, "merge")] < 7


def test_bubble_nunca_passa_da_previsao_do_pior_caso(linhas):
    for l in linhas:
        if l.algoritmo == "bubble":
            assert l.comparacoes <= l.previsao_comparacoes


def test_previsao_teorica():
    linha = lambda alg, n: LinhaMedicao(n, alg, 0, 0, 0, 0, 0)  # noqa: E731
    assert linha("bubble", 100).previsao_comparacoes == 4_950
    assert linha("merge", 1024).previsao_comparacoes == 10_240
    assert linha("quick", 1).previsao_comparacoes == 0


def test_repeticoes_invalidas():
    with pytest.raises(ValueError):
        MedidorDeDesempenho(seed=1, repeticoes=0)


def test_ambiente_informado():
    assert "Python" in MedidorDeDesempenho.ambiente()
