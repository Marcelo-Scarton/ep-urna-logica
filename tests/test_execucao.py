"""Endereço do servidor: local por padrão; público quando a hospedagem informa a porta."""

from urna.__main__ import endereco


def test_sem_porta_no_ambiente_roda_so_no_computador(monkeypatch):
    monkeypatch.delenv("PORT", raising=False)
    assert endereco() == ("127.0.0.1", 5001)


def test_hospedagem_informa_a_porta_e_o_jogo_atende_conexoes_externas(monkeypatch):
    monkeypatch.setenv("PORT", "10000")
    assert endereco() == ("0.0.0.0", 10000)
