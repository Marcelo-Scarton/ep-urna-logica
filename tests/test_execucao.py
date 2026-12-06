"""Endereço do servidor: local por padrão, ou o que a hospedagem informar no ambiente."""

from urna.__main__ import HOST_PADRAO, PORTA_PADRAO, endereco


def test_sem_variaveis_de_ambiente_roda_so_no_computador(monkeypatch):
    monkeypatch.delenv("HOST", raising=False)
    monkeypatch.delenv("PORT", raising=False)
    assert endereco() == (HOST_PADRAO, PORTA_PADRAO) == ("127.0.0.1", 5001)


def test_hospedagem_informa_endereco_e_porta(monkeypatch):
    monkeypatch.setenv("HOST", "0.0.0.0")
    monkeypatch.setenv("PORT", "10000")
    assert endereco() == ("0.0.0.0", 10000)
