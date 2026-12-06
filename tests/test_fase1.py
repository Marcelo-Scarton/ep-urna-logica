import pytest

from urna.core.registro import Registro, Status
from urna.game.auditoria import AuditoriaDeOrdem
from urna.game.fase1 import Fase1

auditoria = AuditoriaDeOrdem()
validar_ordem = auditoria.validar_ordem
validar_integridade = auditoria.validar_integridade

AUDITORIA = ("zona", "secao", "timestamp")


def reg(id_num, zona, secao, timestamp):
    return Registro(f"VR-{id_num:04d}", zona, secao, opcao=1, timestamp=timestamp)


# --- Estado inicial e reprodutibilidade -------------------------------------------------


def test_comeca_embaralhado_pendente_e_sem_selo():
    fase = Fase1(seed=42)
    assert len(fase.lista) == 15
    assert not validar_ordem(fase.lista)
    assert all(r.status is Status.PENDENTE for r in fase.lista)
    assert not fase.selo


def test_mesma_seed_mesmo_lote_embaralhado():
    ids = lambda f: [r.id_registro for r in f.lista]  # noqa: E731
    assert ids(Fase1(seed=7)) == ids(Fase1(seed=7))


# --- Critérios e algoritmo ---------------------------------------------------------------


@pytest.mark.parametrize(
    "campos",
    [(), ("zona", "secao", "timestamp", "opcao"), ("cor",), ("zona", "zona")],
)
def test_criterio_invalido_e_recusado_sem_alterar_a_lista(campos):
    fase = Fase1(seed=42)
    antes = list(fase.lista)
    jogada = fase.ordenar(campos, "bubble")
    assert not jogada.acao
    assert jogada.acao.mensagem
    assert fase.lista == antes


def test_algoritmo_desconhecido_e_recusado():
    fase = Fase1(seed=42)
    assert not fase.ordenar(AUDITORIA, "magico").acao


def test_escolha_valida():
    fase = Fase1(seed=42)
    assert fase.validar_escolha(("zona",), "bubble")
    assert fase.validar_escolha(AUDITORIA, "bubble")


# --- Enigma: chave composta × passadas sucessivas -------------------------------------


def test_ordenar_so_por_zona_e_recusado():
    fase = Fase1(seed=42)
    jogada = fase.ordenar(("zona",), "bubble")
    assert jogada.acao and jogada.integridade
    assert not jogada.ordem
    assert "Posições" in jogada.ordem.mensagem
    assert not fase.selo


def test_chave_composta_conquista_o_selo():
    fase = Fase1(seed=42)
    jogada = fase.ordenar(AUDITORIA, "bubble")
    assert jogada.integridade and jogada.ordem
    assert jogada.selo_conquistado_agora and fase.selo
    assert all(r.status is Status.CONFERIDO for r in fase.lista)


def test_passadas_sucessivas_com_algoritmo_estavel_conquistam_o_selo():
    fase = Fase1(seed=42)
    fase.ordenar(("timestamp",), "bubble")
    fase.ordenar(("secao",), "bubble")
    jogada = fase.ordenar(("zona",), "bubble")
    assert jogada.ordem and fase.selo


def test_passadas_na_ordem_errada_nao_bastam():
    fase = Fase1(seed=42)
    fase.ordenar(("zona",), "bubble")
    fase.ordenar(("secao",), "bubble")
    assert not fase.ordenar(("timestamp",), "bubble").ordem


def test_selo_e_mantido_ao_continuar_explorando():
    fase = Fase1(seed=42)
    fase.ordenar(AUDITORIA, "bubble")
    jogada = fase.ordenar(("opcao",), "bubble")
    assert not jogada.ordem
    assert not jogada.selo_conquistado_agora
    assert fase.selo


def test_reiniciar_restaura_lote_e_remove_selo():
    fase = Fase1(seed=42)
    embaralhado = list(fase.lista)
    fase.ordenar(AUDITORIA, "bubble")
    fase.reiniciar()
    assert fase.lista == embaralhado
    assert not fase.selo
    assert all(r.status is Status.PENDENTE for r in fase.lista)


# --- Validações V1 e V2 isoladas --------------------------------------------------------


def test_v1_detecta_registro_perdido_e_duplicado():
    a, b, c = reg(1, 1, 1, 100), reg(2, 1, 1, 200), reg(3, 1, 1, 300)
    assert validar_integridade([a, b, c], [c, a, b])
    assert not validar_integridade([a, b, c], [a, b])
    assert not validar_integridade([a, b, c], [a, b, b])


def test_v2_lista_vazia_e_unitaria_estao_em_ordem():
    assert validar_ordem([])
    assert validar_ordem([reg(1, 1, 1, 100)])


@pytest.mark.parametrize(
    "a, b, trecho",
    [
        (reg(1, 2, 1, 100), reg(2, 1, 1, 100), "a zona 2 aparece antes da zona 1"),
        (reg(1, 2, 3, 100), reg(2, 2, 1, 100), "ambos na zona 2, mas a seção 3 aparece antes da seção 1"),
        (reg(1, 2, 1, 61300), reg(2, 2, 1, 61200), "17:01:40 aparece antes de 17:00:00"),
    ],
)
def test_v2_aponta_primeiro_par_e_campo_responsavel(a, b, trecho):
    ok = reg(9, 1, 1, 50)
    resultado = validar_ordem([ok, a, b])
    assert not resultado
    assert "Posições 2 e 3" in resultado.mensagem
    assert trecho in resultado.mensagem


# --- Estabilidade: os três algoritmos no enigma -------------------------------------------


@pytest.mark.parametrize("algoritmo", ["bubble", "merge", "quick"])
def test_chave_composta_funciona_com_qualquer_algoritmo(algoritmo):
    fase = Fase1(seed=42)
    assert fase.ordenar(AUDITORIA, algoritmo).ordem
    assert fase.selo


@pytest.mark.parametrize("algoritmo", ["bubble", "merge"])
def test_passadas_sucessivas_funcionam_com_algoritmos_estaveis(algoritmo):
    fase = Fase1(seed=42)
    for campo in ("timestamp", "secao", "zona"):
        jogada = fase.ordenar((campo,), algoritmo)
    assert jogada.ordem and jogada.dica is None


@pytest.mark.parametrize("seed", range(20))
def test_quick_em_passadas_sucessivas_falha_e_iris_explica(seed):
    fase = Fase1(seed)
    for campo in ("timestamp", "secao", "zona"):
        jogada = fase.ordenar((campo,), "quick")
    assert not jogada.ordem
    assert "não é estável" in jogada.dica
    assert not fase.selo


def test_dica_nao_aparece_para_criterio_simplesmente_incompleto():
    """Ordenar só por zona com Quick: o erro é o critério, não a instabilidade."""
    jogada = Fase1(seed=42).ordenar(("zona",), "quick")
    assert not jogada.ordem
    assert jogada.dica is None


def test_dica_nao_aparece_sem_algoritmo_instavel():
    """Passadas sucessivas só com algoritmos estáveis, mas critério errado: sem dica."""
    fase = Fase1(seed=42)
    fase.ordenar(("opcao",), "bubble")
    jogada = fase.ordenar(("zona",), "merge")
    assert not jogada.ordem
    assert jogada.dica is None


def test_organizador_guarda_a_ultima_escolha_mesmo_recusada():
    fase = Fase1(seed=42)
    fase.ordenar(("zona", "zona"), "bubble")
    assert fase.organizador.ultima_escolha == (("zona", "zona"), "bubble")
    fase.reiniciar()
    assert fase.organizador.ultima_escolha == ((), "")
