"""Editor de mapas (bônus, seção 18): edição, validação, verificação pelo solver, JSON e testes."""

import pytest

from urna.core.mapas import mapa_fase3
from urna.game.editor import MODELOS, EditorDeMapas, MapaEditado
from urna.game.solver import Cenario, Solver


@pytest.fixture
def editor():
    return EditorDeMapas()


@pytest.mark.parametrize("modelo", MODELOS)
def test_modelos_sao_validos_e_tem_solucao(editor, modelo):
    assert editor.carregar_modelo(modelo).ok
    assert editor.verificar().aprovado


def test_modelo_da_fase3_reproduz_o_mapa_do_jogo(editor):
    """Mesmo grafo, mesmos créditos: o solver dá o mesmo resultado que no jogo."""
    verificacao = editor.verificar()
    original = Solver().resolver(Cenario.mapa_da_fase3())
    assert verificacao.comparacao.bfs.caminho == original.bfs.caminho
    assert editor.mapa.cenario().grafo.num_canais == mapa_fase3().num_canais


def test_acrescentar_conectar_e_remover_sistema(editor):
    editor.carregar_modelo("vazio")
    assert editor.salvar_sistema("k", "Cofre Leste", pista="chave_azul").ok  # id em minúsculas é aceito
    assert editor.mapa.sistema("K").pista == "chave_azul"
    assert editor.conectar("A", "K").ok
    assert editor.salvar_sistema("F", "Centro de Validação", exige=("chave_azul",)).ok  # atualiza
    assert editor.desconectar("A", "F").ok
    assert editor.conectar("K", "F").ok
    assert editor.verificar().comparacao.bfs.acoes == ["K", "F"]
    resultado = editor.remover_sistema("K")
    assert resultado.ok and "2 canal" in resultado.mensagem
    assert editor.mapa.canais == []


@pytest.mark.parametrize(
    ("acao", "trecho"),
    [
        (lambda e: e.salvar_sistema("1AB", "x"), "Identificador"),
        (lambda e: e.salvar_sistema("ABCDE", "x"), "Identificador"),
        (lambda e: e.salvar_sistema("K", "x", pista="Chave Azul"), "Pista"),
        (lambda e: e.salvar_sistema("K", "x", pista="p", exige=("p",)), "própria pista"),
        (lambda e: e.conectar("A", "A"), "si mesmo"),
        (lambda e: e.conectar("A", "Z"), "existentes"),
        (lambda e: e.conectar("B", "A"), "já existe"),
        (lambda e: e.desconectar("A", "G"), "Não há canal"),
        (lambda e: e.remover_sistema("Z"), "Não há sistema"),
        (lambda e: e.definir_partida("x", "A", "F", 0), "créditos"),
        (lambda e: e.carregar_modelo("xyz"), "desconhecido"),
    ],
)
def test_recusas_explicam_a_regra(editor, acao, trecho):
    resultado = acao(editor)
    assert not resultado.ok and trecho in resultado.mensagem


@pytest.mark.parametrize(
    ("alterar", "trecho"),
    [
        (lambda e: e.salvar_sistema("F", "Centro", exige=("cristal",)), "nenhum sistema oferece"),
        (lambda e: e.definir_partida("x", "A", "Z", 6), "chegada (Z) não existe"),
        (lambda e: e.definir_partida("x", "A", "A", 6), "diferentes"),
    ],
)
def test_problemas_de_estrutura_impedem_a_verificacao(editor, alterar, trecho):
    alterar(editor)
    verificacao = editor.verificar()
    assert not verificacao.aprovado and verificacao.comparacao is None
    assert any(trecho in p for p in verificacao.problemas)


def test_diagnostico_sem_creditos_suficientes(editor):
    editor.definir_partida("Curto", "A", "F", 4)
    verificacao = editor.verificar()
    assert not verificacao.aprovado and "rota mínima custa 5" in verificacao.diagnostico


def test_diagnostico_destino_inalcancavel(editor):
    editor.desconectar("H", "F")
    assert "inalcançável" in editor.verificar().diagnostico


def test_porta_que_so_abre_com_pista_atras_dela_nao_tem_solucao(editor):
    """A pista exigida existe, mas fica num sistema que só se alcança pela própria porta."""
    editor.carregar_modelo("vazio")
    editor.salvar_sistema("K", "Cofre", pista="chave")
    editor.desconectar("A", "F")
    editor.conectar("F", "K")
    editor.salvar_sistema("F", "Centro", exige=("chave",))
    assert "inalcançável" in editor.verificar().diagnostico


def test_json_ida_e_volta(editor):
    editor.salvar_sistema("Z", "Arquivo Extra", pista="selo_extra")
    editor.conectar("Z", "A")
    texto = editor.mapa.para_json()
    outro = EditorDeMapas()
    assert outro.carregar_json(texto).ok
    assert outro.mapa == editor.mapa


@pytest.mark.parametrize(
    ("texto", "trecho"),
    [("{", "JSON válido"), ('{"nome": "x"}', "formato"), ('{"sistemas": [{"nome": "sem id"}]}', "formato"),
     ('{"sistemas": [], "creditos": "muitos"}', "formato")],
)
def test_json_invalido_e_explicado_e_nao_altera_o_mapa(editor, texto, trecho):
    antes = editor.mapa.para_json()
    resultado = editor.carregar_json(texto)
    assert not resultado.ok and trecho in resultado.mensagem
    assert editor.mapa.para_json() == antes


def test_json_com_canal_para_sistema_inexistente_e_apontado_na_verificacao(editor):
    texto = '{"sistemas": [{"id": "A"}, {"id": "F"}], "canais": [["A", "Q"]], "creditos": 3}'
    assert editor.carregar_json(texto).ok
    assert any("inexistente 'Q'" in p for p in editor.verificar().problemas)


def test_area_de_testes_usa_as_regras_do_jogo(editor):
    assert editor.mover("B").acao.ok is False  # sem área de testes aberta
    assert editor.testar().ok
    assert not editor.mover("F").acao.ok  # A não tem canal para F
    for destino in ["B", "H", "D", "H", "F"]:
        assert editor.mover(destino).acao.ok
    assert editor.teste.chegou
    editor.conectar("A", "F")  # mudar o mapa fecha a área de testes
    assert editor.teste is None


def test_mapa_sem_solucao_nao_abre_testes(editor):
    editor.definir_partida("Curto", "A", "F", 2)
    assert not editor.testar().ok and editor.teste is None


def test_limite_de_sistemas(editor):
    editor.carregar_modelo("vazio")
    for i in range(18):
        assert editor.salvar_sistema(f"N{i}", f"Nó {i}").ok
    assert "até 20" in editor.salvar_sistema("N99", "excesso").mensagem


def test_editor_nao_altera_os_mapas_do_jogo(editor):
    editor.salvar_sistema("Z", "Extra")
    editor.conectar("Z", "A")
    editor.carregar_modelo("fase5")
    editor.remover_sistema("RO")
    assert "RO" in Cenario.mapa_da_fase5([1]).grafo and "Z" not in mapa_fase3()


def test_mapa_editado_do_grafo_preserva_portas_e_pistas():
    mapa = MapaEditado.do_grafo("x", mapa_fase3(), 6)
    assert mapa.sistema("F").exige == ("autenticacao",) and mapa.sistema("D").pista == "autenticacao"
