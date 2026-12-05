import pytest

from urna.core.registro import (
    Motivo,
    Registro,
    Status,
    formatar_horario,
    horario_em_segundos,
)


def criar(**alteracoes):
    dados = dict(id_registro="VR-0001", zona=1, secao=1, opcao=1, timestamp=61200)
    dados.update(alteracoes)
    return Registro(**dados)


def test_registro_valido_comeca_pendente():
    r = criar()
    assert r.status is Status.PENDENTE
    assert r.motivo is None
    assert r.horario == "17:00:00"


@pytest.mark.parametrize("id_invalido", ["VR-81", "vr-0081", "VR-00811", "XX-0081", "", 81])
def test_rejeita_identificador_malformado(id_invalido):
    with pytest.raises(ValueError):
        criar(id_registro=id_invalido)


@pytest.mark.parametrize("campo", ["zona", "secao"])
@pytest.mark.parametrize("valor", [0, -1, "2", 1.5, True])
def test_rejeita_zona_ou_secao_invalida(campo, valor):
    with pytest.raises(ValueError):
        criar(**{campo: valor})


@pytest.mark.parametrize("valor", [-1, 86400, "18:00:00"])
def test_rejeita_timestamp_impossivel(valor):
    with pytest.raises(ValueError):
        criar(timestamp=valor)


def test_aceita_opcao_fora_da_faixa():
    """Opção inexistente é regra de domínio: o registro existe para ser detectado na conferência."""
    assert criar(opcao=7).opcao == 7


def test_rejeita_opcao_nao_inteira():
    with pytest.raises(ValueError):
        criar(opcao="3")


def test_motivo_exige_status_divergente():
    with pytest.raises(ValueError):
        criar(motivo=Motivo.ID_DUPLICADO)
    r = criar(status=Status.DIVERGENTE, motivo=Motivo.ID_DUPLICADO)
    assert r.motivo is Motivo.ID_DUPLICADO


def test_conversao_de_horario():
    assert horario_em_segundos(18, 42, 10) == 67330
    assert formatar_horario(67330) == "18:42:10"
    assert formatar_horario(0) == "00:00:00"
