import pytest

from urna.core.gerador import GeradorDeLotes as G


def gerar_lote(tamanho, seed):
    return G(seed).gerar(tamanho)


def embaralhar(itens, seed):
    return G(seed).embaralhar(itens)


def chaves(lote):
    return [(r.zona, r.secao, r.timestamp) for r in lote]


def test_mesma_seed_gera_mesmo_lote():
    assert chaves(gerar_lote(15, seed=42)) == chaves(gerar_lote(15, seed=42))


def test_seeds_diferentes_geram_lotes_diferentes():
    assert chaves(gerar_lote(15, seed=1)) != chaves(gerar_lote(15, seed=2))


@pytest.mark.parametrize("tamanho", [0, 1])
def test_lotes_vazio_e_unitario(tamanho):
    assert len(gerar_lote(tamanho, seed=7)) == tamanho


def test_tamanho_negativo_e_rejeitado():
    with pytest.raises(ValueError):
        gerar_lote(-1, seed=7)


@pytest.mark.parametrize("seed", range(20))
def test_garantias_do_enigma(seed):
    lote = gerar_lote(15, seed)

    ids = [r.id_registro for r in lote]
    assert len(set(ids)) == len(ids), "identificadores devem ser únicos"

    assert len(set(chaves(lote))) == len(lote), "não pode haver empate total"

    mesmo_horario_zonas_diferentes = any(
        a.timestamp == b.timestamp and a.zona != b.zona
        for i, a in enumerate(lote)
        for b in lote[i + 1 :]
    )
    assert mesmo_horario_zonas_diferentes

    mesma_zona_e_secao = any(
        (a.zona, a.secao) == (b.zona, b.secao) for i, a in enumerate(lote) for b in lote[i + 1 :]
    )
    assert mesma_zona_e_secao


def test_valores_dentro_das_faixas():
    for r in gerar_lote(500, seed=3):
        assert 1 <= r.zona <= G.ZONAS
        assert 1 <= r.secao <= G.SECOES
        assert 1 <= r.opcao <= G.OPCOES
        assert G.INICIO_JANELA <= r.timestamp <= G.FIM_JANELA


def test_embaralhar_e_reproduzivel_e_preserva_elementos():
    lote = gerar_lote(15, seed=42)
    a = embaralhar(lote, seed=99)
    b = embaralhar(lote, seed=99)
    assert [r.id_registro for r in a] == [r.id_registro for r in b]
    assert sorted(r.id_registro for r in a) == sorted(r.id_registro for r in lote)
    assert [r.id_registro for r in a] != [r.id_registro for r in lote]


def test_embaralhar_nao_altera_a_lista_original():
    lote = gerar_lote(10, seed=5)
    ids_antes = [r.id_registro for r in lote]
    embaralhar(lote, seed=1)
    assert [r.id_registro for r in lote] == ids_antes


@pytest.mark.parametrize("itens", [[], [1]])
def test_embaralhar_vazio_e_unitario(itens):
    assert embaralhar(itens, seed=1) == itens
