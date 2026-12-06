"""Testes da progressão da partida (regras gerais: docs/01-escopo-e-narrativa.md, seção 5)."""

from urna.game.jogo import Jogo


def concluir_fase1(jogo):
    jogo.fase1.ordenar(("zona", "secao", "timestamp"), "merge")


def test_comeca_na_fase1_sem_selos():
    jogo = Jogo(seed=5)
    assert jogo.numero_fase_atual == 1 and jogo.selos == [] and not jogo.cofre_aberto


def test_nao_avanca_sem_selo():
    jogo = Jogo()
    resultado = jogo.avancar()
    assert not resultado.ok and "Selo da Ordem" in resultado.mensagem
    assert jogo.numero_fase_atual == 1


def test_avanca_com_selo_e_mantem_o_anterior():
    jogo = Jogo()
    concluir_fase1(jogo)
    assert jogo.avancar().ok
    assert jogo.numero_fase_atual == 2
    assert jogo.selos == ["Selo da Ordem"]


def test_reiniciar_fase_atinge_so_a_fase_atual():
    jogo = Jogo()
    concluir_fase1(jogo)
    jogo.avancar()
    jogo.fase2.executar("guardar_na_pilha")
    jogo.reiniciar_fase()
    assert len(jogo.fase2.triagem.fila) == 6
    assert jogo.selos == ["Selo da Ordem"]  # sem efeito cascata


def test_reiniciar_jogo_com_outra_seed():
    jogo = Jogo(seed=1)
    concluir_fase1(jogo)
    jogo.avancar()
    jogo.reiniciar_jogo(seed=99)
    assert jogo.seed == 99 and jogo.fase5.seed == 99
    assert jogo.numero_fase_atual == 1 and jogo.selos == []


def test_reiniciar_jogo_mantem_a_seed_se_nao_informada():
    jogo = Jogo(seed=7)
    jogo.reiniciar_jogo()
    assert jogo.seed == 7


def test_codinome():
    assert Jogo(codinome="  Corvo ").codinome == "Corvo"
    assert Jogo(codinome="   ").codinome == Jogo.CODINOME_PADRAO != "Analista"  # evita "Analista Analista"


def test_valores_aceitos_para_a_seed():
    assert Jogo.validar_seed(Jogo.SEED_MINIMA)
    assert Jogo.validar_seed(Jogo.SEED_MAXIMA)
    assert Jogo.validar_seed(Jogo.SEED_PADRAO)
    for invalida in (-1, Jogo.SEED_MAXIMA + 1, None):
        recusa = Jogo.validar_seed(invalida)
        assert not recusa
        assert "0 a 99999" in recusa.mensagem
