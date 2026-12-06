# Etapa 10 — Interface e narrativa

Roteiro (seção 13): apresentar o estado do jogo com clareza; textos, pistas, feedback, progresso
e reinício; a narrativa deve ajudar a entender as regras.

## 1. Decisões

| Decisão | Escolha | Motivo |
|---|---|---|
| Estilo visual | "Console de auditoria": fundo escuro, dados em fonte monoespaçada, destaques em ciano (ÍRIS, ações), âmbar (alertas, caminho) e verde/vermelho (aceito/recusado) | Combina com a leitura digital do mapa (rede de auditoria) e com a ÍRIS como sistema. Um único CSS local (`web/static/estilo.css`), sem framework. |
| Interação | htmx 2.0.7 servido localmente (`web/static/htmx.min.js`, idêntico byte a byte nas CDNs jsDelivr e unpkg) | Cada ação atualiza só o `<main>`, sem recarregar a página, e continua funcionando sem internet. |
| Sem JavaScript | Todo formulário também tem `method`/`action` | Se o htmx não carregar, o envio normal leva à mesma página: o servidor devolve o mesmo conteúdo nos dois casos (o FastHTML omite `<html>`/`<head>` nas requisições do htmx). |
| Mapa | SVG gerado no servidor, com posições fixas iguais aos diagramas de `02-regras.md` | Vizinhos são clicáveis (htmx); os mesmos movimentos aparecem como botões, para funcionar sem JavaScript e com leitores de tela. |
| Ações proibidas | Botões sempre habilitados | Uma ação inválida é recusada com a explicação da regra (seção 6.3/6.4) — o erro faz parte do aprendizado. |
| Separação | `web/` só apresenta; regras em `game/`, estruturas e algoritmos em `core/` | Seção 12 do enunciado. A web não altera estado sem passar pelas classes de jogo. |

## 2. Organização do código

| Módulo | Conteúdo |
|---|---|
| `web/app.py` | Cria o app (cabeçalhos locais) e registra as rotas de cada tela. |
| `web/sessao.py` | Uma partida em memória por sessão; acesso às fases (campanha sem volta). |
| `web/componentes.py` | Página, cabeçalho (analista, seed, fase, selos, reiniciar, menu), fala da ÍRIS, mensagens, formulários com htmx, formatação de estados e chaves. |
| `web/paineis.py` | Painéis reaproveitados: registros e ordenação (Fases 1 e 5), triagem (2 e 5), mapa (3 e 5), solver e árvore de busca (5 e Resolver). |
| `web/mapa_svg.py` | Desenho do mapa. |
| `web/narrativa.py` | Falas da ÍRIS (abertura, fases, etapas da Fase 5, final) e a explicação BFS × DFS. |
| `web/telas/` | Menu e progressão; Fases 1–3; Fase 4; Fase 5; Resolver, Resultados e Instruções. |

## 3. Telas

- **Menu (RF01)**: Jogar (ou Continuar/Nova partida), Resolver, Instruções, Resultados, Sair.
- **Nova partida**: abertura da ÍRIS, codinome e seed editável.
- **Cabeçalho das fases (RF02)**: estado da partida, selos conquistados, "Reiniciar fase" e menu.
- **Fase 1**: tabela do lote, critério (até 3 campos) e algoritmo; métricas, V1, V2 e dica de
  estabilidade.
- **Fase 2**: fila, pilha, custódia e quarentena como cartões; seis ações (incluindo Desfazer, com
  o tamanho do histórico); mensagens de recusa e de impasse.
- **Fase 3**: mapa, painel com os quatro componentes do estado (seção 7.3), caminho, Desfazer;
  avisos de trecho repetido e de impasse. As pistas ficam ocultas até serem coletadas.
- **Fase 4**: chave por caixas de seleção; "Próximo passo" mostra o estado expandido, os gerados
  com chave e classificação (novo, repetido, colisão) e a fila; "Executar tudo"; ao final, fala
  da ÍRIS, métricas, árvore AVL desenhada e registro de rotações (antes/depois); consultas ao
  cofre com o caminho percorrido na árvore.
- **Fase 5**: trilha das etapas; cada etapa reaproveita o painel da fase correspondente; o
  relatório tem as seis seções, a tabela BFS × DFS, as árvores de busca e o veredito C1–C6.
- **Resolver**: cenário 1, cenário 2 com seções marcadas ou derivadas de uma seed; tabela de
  métricas (RF10), árvores de busca e ordem de visita (RF07).
- **Resultados**: progresso da partida e medição de desempenho das ordenações.
- **Instruções**: objetivo, resumo de cada fase e regras gerais.
