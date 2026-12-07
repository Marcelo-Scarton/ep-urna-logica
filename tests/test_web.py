"""Testes da interface web: rotas, acesso às fases e uma campanha completa pelo navegador
(sem servidor real, com o cliente de testes do Starlette)."""

import re

import pytest
from starlette.testclient import TestClient

from urna.game.navegacao import NavegacaoNoMapa
from urna.game.solver import Cenario, Solver
from urna.game.triagem import RegrasDeCustodia
from urna.web.app import app
from urna.web.mapa_svg import ESPACO_X, LARGURA_LETRA, MARGEM, desenhar_mapa
from urna.web.paineis import normalizar_criterios
from urna.web.sessao import jogos

AUDITORIA = {"criterio1": "zona", "criterio2": "secao", "criterio3": "timestamp", "algoritmo": "merge"}
SOLUCAO_FASE2 = ["guardar_na_pilha", "aceitar_da_fila", "quarentena_da_fila", "aceitar_da_fila",
                 "aceitar_da_pilha", "quarentena_da_fila", "aceitar_da_fila"]  # fmt: skip


@pytest.fixture
def cliente():
    return TestClient(app)


def nova_partida(cliente):
    resposta = cliente.post("/novo", data={"codinome": "Corvo"})
    assert resposta.url.path == "/fase1"
    return resposta


def jogo_recente():
    """A partida criada por último (o repositório guarda as partidas em memória, em ordem)."""
    return list(jogos._jogos.values())[-1]  # noqa: SLF001 — inspeção em teste


# --- Páginas e recursos estáticos ------------------------------------------------------------------


@pytest.mark.parametrize("url", ["/", "/novo", "/instrucoes", "/resolver", "/resultados", "/sair"])
def test_paginas_publicas(cliente, url):
    resposta = cliente.get(url)
    assert resposta.status_code == 200
    assert "Urna Lógica" in resposta.text


def test_menu_tem_as_opcoes_do_rf01(cliente):
    texto = cliente.get("/").text
    for opcao in ("Jogar", "Resolver", "Instruções", "Resultados", "Sair"):
        assert opcao in texto


def test_htmx_e_estilo_servidos_localmente(cliente):
    pagina = cliente.get("/").text
    assert 'src="/htmx.min.js"' in pagina and "cdn" not in pagina.lower()
    assert cliente.get("/htmx.min.js").status_code == 200
    assert cliente.get("/estilo.css").status_code == 200
    assert 'href="/estilo.css?v=' in pagina  # versão no endereço: o navegador não usa CSS antigo do cache
    assert 'src="/animacoes.js?v=' in pagina and cliente.get("/animacoes.js").status_code == 200


def test_requisicao_htmx_recebe_so_o_conteudo(cliente):
    resposta = cliente.get("/instrucoes", headers={"HX-Request": "true"})
    assert 'id="conteudo"' in resposta.text and 'aria-label="Menu principal"' in resposta.text
    assert "<html" not in resposta.text


def test_fase_sem_partida_orienta_a_comecar(cliente):
    assert "Não há partida em andamento" in cliente.get("/fase1").text


# --- Acesso às fases --------------------------------------------------------------------------------


def test_fase_bloqueada_e_concluida(cliente):
    nova_partida(cliente)
    assert "ainda está bloqueada" in cliente.get("/fase3").text
    cliente.post("/fase1/ordenar", data=AUDITORIA)
    cliente.post("/avancar")
    assert "já foi concluída" in cliente.get("/fase1").text
    assert "não pode ser reaberta" in cliente.post("/fase1/ordenar", data=AUDITORIA).text


def test_nao_avanca_sem_selo(cliente):
    nova_partida(cliente)
    assert cliente.post("/avancar").url.path == "/fase1"


def test_reiniciar_fase(cliente):
    nova_partida(cliente)
    assert "Selo da Ordem conquistado" in cliente.post("/fase1/ordenar", data=AUDITORIA).text
    texto = cliente.post("/reiniciar-fase").text
    assert "Selo da Ordem conquistado" not in texto


# --- Campanha completa -------------------------------------------------------------------------------


def test_campanha_completa_pelo_navegador(cliente):
    nova_partida(cliente)
    assert "Analista Corvo" in cliente.get("/fase1").text

    # Fase 1
    assert "Selo da Ordem conquistado" in cliente.post("/fase1/ordenar", data=AUDITORIA).text
    assert cliente.post("/avancar").url.path == "/fase2"

    # Fase 2
    assert "pilha temporária está vazia" in cliente.post("/fase2/acao", data={"acao": "aceitar_da_pilha"}).text
    for acao in SOLUCAO_FASE2:
        texto = cliente.post("/fase2/acao", data={"acao": acao}).text
    assert "Selo da Custódia conquistado" in texto
    cliente.post("/avancar")

    # Fase 3 (com uma recusa no caminho)
    cliente.post("/fase3/mover", data={"destino": "B"})
    cliente.post("/fase3/mover", data={"destino": "H"})
    assert "Acesso negado" in cliente.post("/fase3/mover", data={"destino": "F"}).text
    for destino in ("D", "H", "F"):
        texto = cliente.post("/fase3/mover", data={"destino": destino}).text
    assert "Selo da Rota conquistado" in texto
    cliente.post("/avancar")

    # Fase 4
    texto = cliente.post("/fase4/explorar", data={"componentes": ["posicao"]}).text
    assert "passo 0 de" in texto and "Objetivo da fase" in texto
    assert "só a situação inicial" in texto and 'class="avl"' in texto and "Como ler um nó" in texto
    previa = cliente.post("/fase4/comparar", data={"componentes": ["posicao"]}).text
    assert "Mesma chave" in previa and "Chaves diferentes" not in previa
    previa = cliente.post("/fase4/comparar", data={"componentes": ["posicao", "pistas", "creditos"]}).text
    assert "Mesma chave" not in previa and previa.count("Chaves diferentes") == 2
    texto = cliente.post("/fase4/passo").text
    assert "Passo 1: a ÍRIS está em A" in texto and "O cofre após o passo 1" in texto
    assert "Não encontrei rota" in cliente.post("/fase4/tudo").text
    cliente.post("/fase4/explorar", data={"componentes": ["posicao", "pistas", "creditos"]})
    texto = cliente.post("/fase4/tudo").text
    assert "nenhuma colisão" in texto and "3. Consulte o cofre" in texto
    cliente.post("/fase4/consultar", data={"posicao": "H", "pistas": ["autenticacao"], "creditos": "2"})
    texto = cliente.post("/fase4/consultar", data={"posicao": "F", "creditos": "6"}).text
    assert "não encontrado" in texto and "Selo da Memória conquistado" in texto
    assert "Caminho da consulta na árvore AVL" in texto
    cliente.post("/avancar")

    # Fase 5: um cartão por lote, do desafio menor para o maior
    texto = cliente.get("/fase5").text
    assert texto.count("Auditar este lote") == 3
    assert texto.index("Lote da Zona 2") < texto.index("Lote da Zona 1") < texto.index("Lote da Zona 3")
    cliente.post("/fase5/zona", data={"zona": "2"})
    assert "Organização" in cliente.post("/fase5/ordenar", data=AUDITORIA).text
    fase5 = jogo_recente().fase5
    esperada = [e.id_evidencia for e in RegrasDeCustodia.sequencia_esperada(fase5.evidencias)]
    triagem = fase5.triagem
    while not triagem.fila.is_empty():
        frente = triagem.fila.peek()
        vez = len(triagem.custodia) < len(esperada) and frente.id_evidencia == esperada[len(triagem.custodia)]
        acao = "quarentena_da_fila" if not frente.assinatura_valida else "aceitar_da_fila" if vez else "guardar_na_pilha"
        cliente.post("/fase5/triar", data={"acao": acao})
        while not triagem.pilha.is_empty() and triagem.pilha.peek().id_evidencia == esperada[len(triagem.custodia)]:
            cliente.post("/fase5/triar", data={"acao": "aceitar_da_pilha"})
    for destino in Solver().resolver(fase5.cenario).bfs.acoes:
        texto = cliente.post("/fase5/mover", data={"destino": destino}).text
    assert "Trilha consistente" in texto
    assert "Selo da Verificação conquistado" in texto and "Cofre de Verificação está aberto" in texto
    assert jogo_recente().cofre_aberto
    # fim da campanha: próximos passos, motivos em palavras e o Início leva ao relatório
    assert "E agora?" in texto and 'href="/resultados"' in texto and 'href="/editor"' in texto
    assert "opções inexistentes" in texto and "OPCAO_INEXISTENTE" not in texto.split("Relatório de consistência")[1]
    inicio = cliente.get("/").text
    assert "Ver o relatório final" in inicio and "Continuar partida" not in inicio


# --- Resolver e Resultados ---------------------------------------------------------------------------


def test_resolver_nao_pede_escolhas(cliente):
    html = cliente.get("/resolver").text
    assert "Executar o modo automático" in html
    assert "<select" not in html and 'type="checkbox"' not in html and "<input" not in html


def test_resolver_joga_a_partida_inteira(cliente):
    texto = cliente.post("/resolver").text
    assert "Partida automática · zona 1 na Fase 5" in texto
    assert "Conquistei os cinco selos" in texto
    for numero in range(1, 6):
        assert f"Fase {numero} — " in texto
    assert "Cenário 1 (mapa da Fase 3)" in texto and "Cenário 2" in texto
    assert "Relatório de consistência" in texto and "Trilha consistente" in texto


def test_resolver_nao_altera_a_partida_da_pessoa(cliente):
    nova_partida(cliente)
    assert "Conquistei os cinco selos" in cliente.post("/resolver").text
    jogo = jogo_recente()
    assert jogo.codinome == "Corvo" and jogo.numero_fase_atual == 1 and not jogo.selos


def test_medicao_de_desempenho(cliente, monkeypatch):
    from urna.core import medicao

    monkeypatch.setattr(medicao.MedidorDeDesempenho, "TAMANHOS", (10, 20))
    monkeypatch.setattr(medicao.MedidorDeDesempenho.__init__, "__defaults__", ((10, 20), 1))
    texto = cliente.post("/resultados/medir").text
    assert "Previsão teórica" in texto and "Ambiente" in texto


# --- Interface: tela inicial, menu superior e saída com confirmação ---------------------------------


def test_tela_inicial_apresenta_o_jogo_e_as_cinco_fases(cliente):
    texto = cliente.get("/").text
    assert "O Enigma da Eleição de Verídia" in texto and "falha de sincronização" in texto
    for titulo in ("O Arquivo Embaralhado", "A Central de Triagem", "O Mapa das Seções",
                   "O Cofre dos Estados", "A Auditoria Final"):
        assert titulo in texto
    assert "Começar partida" in texto


def test_menu_superior_marca_a_secao_atual(cliente):
    assert 'aria-current="page" class="ativo">Resolver<' in cliente.get("/resolver").text
    nova_partida(cliente)
    assert 'aria-current="page" class="ativo">Jogar<' in cliente.get("/fase1").text


def test_sair_pede_confirmacao_antes_de_encerrar(cliente):
    nova_partida(cliente)
    assert "Encerrar a partida?" in cliente.get("/sair").text
    assert "Continuar partida" in cliente.get("/").text  # o GET só pergunta, não encerra
    assert "Até logo" in cliente.post("/sair").text
    assert "Começar partida" in cliente.get("/").text


def test_reiniciar_fase_pede_confirmacao(cliente):
    nova_partida(cliente)
    assert 'hx-confirm="Reiniciar a fase atual?' in cliente.get("/fase1").text


# --- Formulário de ordenação: critérios dinâmicos e escolha preservada ------------------------------


def opcoes_do_seletor(html: str, nome: str) -> list[str]:
    trecho = re.search(rf'<select name="{nome}"[^>]*>(.*?)</select>', html, re.S).group(1)
    return re.findall(r'<option value="([^"]*)"', trecho)


def test_criterio_usado_nao_aparece_nos_outros_seletores(cliente):
    html = cliente.get("/ordenacao/criterios", params={"criterio1": "zona", "criterio2": "secao"}).text
    assert "zona" in opcoes_do_seletor(html, "criterio1") and "secao" not in opcoes_do_seletor(html, "criterio1")
    assert "secao" in opcoes_do_seletor(html, "criterio2") and "zona" not in opcoes_do_seletor(html, "criterio2")
    assert {"zona", "secao"}.isdisjoint(opcoes_do_seletor(html, "criterio3"))


def test_criterio_so_abre_depois_do_anterior(cliente):
    html = cliente.get("/ordenacao/criterios", params={"criterio1": "zona"}).text
    assert re.search(r'<select name="criterio2"(?![^>]*disabled)', html)
    assert re.search(r'<select name="criterio3"[^>]*disabled', html)


def test_repeticao_e_lacunas_sao_normalizadas():
    assert normalizar_criterios(("zona", "", "zona", "secao")) == ("zona", "secao")
    assert normalizar_criterios(("invalido", "timestamp")) == ("timestamp",)


def test_formulario_mantem_a_ultima_escolha(cliente):
    nova_partida(cliente)
    html = cliente.post("/fase1/ordenar", data={"criterio1": "secao", "criterio2": "zona", "algoritmo": "merge"}).text
    assert re.search(r'<option value="secao" selected', html)
    assert re.search(r'<option value="zona" selected', html)
    assert re.search(r'<option value="merge" selected', html)


def test_sem_escolha_o_primeiro_campo_ja_conta_como_escolhido(cliente):
    html = cliente.get("/ordenacao/criterios").text
    assert opcoes_do_seletor(html, "criterio2") == ["", "secao", "timestamp", "opcao", "id_registro"]
    assert re.search(r'<select name="criterio2"(?![^>]*disabled)', html)


def test_fase2_mostra_a_custodia_esperada_com_progresso(cliente):
    nova_partida(cliente)
    jogo_recente().numero_fase_atual = 2
    html = cliente.get("/fase2").text
    assert "Custódia esperada" in html
    assert re.search(r'class="meta proxima"[^>]*>E2 · ', html)
    cliente.post("/fase2/acao", data={"acao": "guardar_na_pilha"})
    html = cliente.post("/fase2/acao", data={"acao": "aceitar_da_fila"}).text  # E2 entra na custódia
    assert re.search(r'class="meta feita"[^>]*>✓ E2 · ', html)
    assert re.search(r'class="meta proxima"[^>]*>E4 · ', html)


def test_nova_partida_nao_pede_seed(cliente):
    html = cliente.get("/novo").text
    assert 'name="codinome"' in html and 'name="seed"' not in html and "seed" not in html.lower()


def test_tela_inicial_nao_repete_a_historia(cliente):
    texto = cliente.get("/").text
    assert texto.count("falha de sincronização") == 1
    assert "A missão" not in texto and "A ÍRIS guia você" in texto


def test_resolver_mostra_as_jogadas_sem_precisar_expandir(cliente):
    texto = cliente.post("/resolver").text
    for numero in range(1, 6):
        assert f'id="fase-auto-{numero}"' in texto and f'href="#fase-auto-{numero}"' in texto
    assert 'class="lista-jogadas"' in texto and "Como resolvi:" in texto
    # o que continua recolhido diz o que há dentro
    assert texto.count('class="expansivel"') >= 5  # as buscas de cada fase
    # a árvore de busca de cada mapa, passo a passo (bônus)
    assert 'id="busca-fase3"' in texto and texto.count('class="painel visualizador-busca"') == 2


def test_nova_partida_explica_o_codinome_e_o_proximo_passo(cliente):
    texto = cliente.get("/novo").text
    assert "Codinome (opcional)" in texto and "Analista Sentinela" in texto
    assert "comece a partida: vamos pela Fase 1" in texto
    assert "hx-confirm" not in texto  # nada a perder ainda


def test_nova_partida_avisa_e_confirma_quando_ha_partida_em_andamento(cliente):
    nova_partida(cliente)
    texto = cliente.get("/novo").text
    assert "partida em andamento, na Fase 1" in texto and "descarta essa partida" in texto
    assert "hx-confirm" in texto and "Começar nova partida" in texto
    assert 'href="/jogar"' in texto and "Continuar na Fase 1" in texto


# --- Bônus: estruturas animadas (seção 18) ----------------------------------------------------


def test_triagem_destaca_a_movimentacao_e_a_operacao(cliente):
    nova_partida(cliente)
    cliente.post("/fase1/ordenar", data=AUDITORIA)
    cliente.post("/avancar")
    texto = cliente.post("/fase2/acao", data={"acao": "guardar_na_pilha"}).text
    assert "fila.dequeue() → pilha.push(E1)" in texto
    assert texto.count('class="item saindo com-destino"') == 1 and texto.count('item chegou') == 1
    # a evidência tem a mesma chave de movimento na origem e no destino (animacoes.js)
    assert 'data-flip="evidencia:E1"' in texto
    texto = cliente.post("/fase2/acao", data={"acao": "desfazer"}).text
    assert "historico.pop() → pilha.pop()" in texto and "E1 na frente" in texto
    assert "cabeça" not in texto  # listas vazias
    cliente.post("/fase2/acao", data={"acao": "guardar_na_pilha"})
    texto = cliente.post("/fase2/acao", data={"acao": "aceitar_da_fila"}).text
    assert "custódia.inserir_fim(E2)" in texto and "cabeça / cauda" in texto
    # a pilha esvazia: o fantasma da E1 encolhe e a pilha já se mostra vazia
    cliente.post("/fase2/acao", data={"acao": "quarentena_da_fila"})
    cliente.post("/fase2/acao", data={"acao": "aceitar_da_fila"})
    texto = cliente.post("/fase2/acao", data={"acao": "aceitar_da_pilha"}).text
    pilha = texto.split("Pilha temporária")[1].split("Lista de custódia")[0]
    assert "saindo" in pilha and "vazia" in pilha


def test_instrucoes_explicam_desfazer_e_os_outros_menus(cliente):
    texto = cliente.get("/instrucoes").text
    for trecho in ("Desfazer", "impasse", "Resultados:", "Resolver:", "Editor:"):
        assert trecho in texto


def test_mapa_alarga_para_o_rotulo_da_porta_nao_ser_cortado():
    """F fica na borda direita; com três laudos, o rótulo da porta é mais largo que a margem."""
    cenario = Cenario.mapa_da_fase5([1, 3, 4])
    svg = desenhar_mapa(NavegacaoNoMapa(cenario.grafo, cenario.inicial, cenario.destino), "", True).__html__()
    inicio, _, largura, _ = map(float, re.search(r'viewbox="([^"]+)"', svg)[1].split())
    rotulo = "🔒 laudo S1, laudo S3, laudo S4"
    x_de_f = MARGEM + 4 * ESPACO_X
    assert inicio + largura >= x_de_f + len(rotulo) * LARGURA_LETRA / 2


def test_busca_passo_a_passo_por_htmx(cliente):
    cabecalho = {"HX-Request": "true"}
    inicio = cliente.get("/busca?secoes=&algoritmo=bfs&passo=0", headers=cabecalho).text
    assert "começa com a situação inicial" in inicio and "<html" not in inicio
    assert 'hx-get="/busca?secoes=&amp;algoritmo=bfs&amp;passo=1"' in inicio
    passo = cliente.get("/busca?secoes=&algoritmo=bfs&passo=1", headers=cabecalho).text
    assert "Passo 1: a BFS tira (A" in passo and "no-busca atual" in passo and "Fila (frente → fim)" in passo
    final = cliente.get("/busca?secoes=1,4&algoritmo=dfs&passo=9999", headers=cabecalho).text
    assert "Chegou ao Centro de Validação" in final and "Pilha da recursão" in final
    assert "solucao" in final and "Próximo passo" not in final and "Recomeçar" in final
    # reprodução automática: oculta sem JavaScript, e só enquanto há próximo passo
    assert 'data-reproduzir' in passo and 'data-proximo' in passo and "hidden" in passo
    assert 'data-reproduzir' not in final


def test_busca_passo_a_passo_sem_javascript_e_parametros_invalidos(cliente):
    pagina_inteira = cliente.get("/busca?secoes=1&algoritmo=dfs&passo=2").text
    assert "<html" in pagina_inteira and "Passo 2: a DFS entra em" in pagina_inteira
    assert "Cenário inválido" in cliente.get("/busca?secoes=x", headers={"HX-Request": "true"}).text
    assert "BFS tira" in cliente.get("/busca?algoritmo=zzz&passo=1", headers={"HX-Request": "true"}).text


def test_a_estrela_na_comparacao_e_na_busca_passo_a_passo(cliente):
    texto = cliente.post("/resolver").text
    assert "BFS × DFS × A* em dois cenários" in texto and "fila de prioridade" in texto
    assert texto.count("<td>A*</td>") == 3  # Fases 3 e 5 do Resolver e o relatório final
    cabecalho = {"HX-Request": "true"}
    passo = cliente.get("/busca?secoes=1&algoritmo=aestrela&passo=2", headers=cabecalho).text
    assert "Passo 2: o A* tira" in passo and "Fila de prioridade" in passo and "f = " in passo
    final = cliente.get("/busca?secoes=1&algoritmo=aestrela&passo=999", headers=cabecalho).text
    assert "Chegou ao Centro de Validação" in final and "6 travessias" in final


# --- Bônus: editor de mapas (seção 18) ---------------------------------------------------------


def test_editor_monta_verifica_testa_e_salva_sem_tocar_a_partida(cliente):
    nova_partida(cliente)
    jogo = jogo_recente()
    texto = cliente.get("/editor").text
    assert 'href="/editor"' in texto and "Mapa com solução" in texto and "<svg" in texto
    assert "Sistema K acrescentado" in cliente.post("/editor/sistema", data={"id_sistema": "K", "nome": "Cofre",
                                                                            "pista": "chave", "exige": ""}).text
    assert "Canal K–F criado" in cliente.post("/editor/canal", data={"a": "K", "b": "F"}).text
    texto = cliente.post("/editor/partida", data={"nome": "Curto", "origem": "A", "destino": "F", "creditos": "2"}).text
    assert "Sem solução com 2 créditos" in texto and "Testar o mapa" not in texto
    cliente.post("/editor/partida", data={"nome": "Curto", "origem": "A", "destino": "F", "creditos": "6"})
    assert "Área de testes" in cliente.post("/editor/testar").text
    json_do_mapa = cliente.get("/editor/mapa.json")
    assert json_do_mapa.headers["content-disposition"].startswith("attachment") and '"K"' in json_do_mapa.text
    cliente.post("/editor/modelo", data={"modelo": "vazio"})
    texto = cliente.post("/editor/json", files={"arquivo": ("m.json", json_do_mapa.content, "application/json")}).text
    assert "Mapa carregado: Curto" in texto
    assert "não é um JSON válido" in cliente.post("/editor/json", data={"texto": "{"}).text
    # a partida em andamento não mudou
    assert jogo is jogo_recente() and jogo.numero_fase_atual == 1 and "K" not in jogo.fase3.navegacao.grafo


def test_editor_com_estrutura_invalida_mostra_os_problemas(cliente):
    cliente.post("/editor/modelo", data={"modelo": "vazio"})
    texto = cliente.post("/editor/sistema", data={"id_sistema": "F", "nome": "Centro", "exige": "cristal"}).text
    assert "nenhum sistema oferece" in texto and "A prévia do mapa aparece" in texto
