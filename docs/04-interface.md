# Etapa 10 — Interface e narrativa

Roteiro (seção 13): apresentar o estado do jogo com clareza; textos, pistas, feedback, progresso
e reinício; a narrativa deve ajudar a entender as regras.

## 1. Decisões

| Decisão | Escolha | Motivo |
|---|---|---|
| Estilo visual | Tema claro institucional (revisto após a primeira versão, um "console" escuro com destaques neon): fundo cinza-claro, cartões brancos, azul-marinho como cor de marca e de ação; verde, âmbar e vermelho só para status, sempre com texto ou símbolo (✓, !, ✕); fonte sem serifa nos textos e monoespaçada só nos dados; visual sóbrio (cores sólidas, cantos de 4px, sem emojis nem gradientes) | Leitura mais confortável de textos longos e tabelas, contraste mínimo de 4,5:1 (WCAG AA) e aparência de painel oficial de auditoria. Um único CSS local (`web/static/estilo.css`), sem framework. |
| Cache do estilo | Endereço do CSS com a versão do arquivo (`/estilo.css?v=<hash>`) | Ao mudar o estilo, o navegador baixa o novo; antes, uma cópia antiga em cache com o HTML novo desmontava o layout. |
| Interação | htmx 2.0.7 servido localmente (`web/static/htmx.min.js`, idêntico byte a byte nas CDNs jsDelivr e unpkg) | Cada ação atualiza só o conteúdo da página (`#conteudo`), sem recarregar, e continua funcionando sem internet. |
| Sem JavaScript | Todo formulário também tem `method`/`action` | Se o htmx não carregar, o envio normal leva à mesma página: o servidor devolve o mesmo conteúdo nos dois casos (o FastHTML omite `<html>`/`<head>` nas requisições do htmx). |
| JavaScript próprio | Só na apresentação, em `web/static/animacoes.js` (versionado como o CSS): movimento contínuo entre um quadro e o seguinte, reprodução automática e rolagem até o nó atual | Regras, estruturas e algoritmos continuam em Python, no servidor; o script não decide nem calcula nada do jogo. Sem ele, o jogo funciona igual, só sem o movimento. Revisto em 07/12/2026: antes o projeto não tinha JavaScript próprio. |
| Mapa | SVG gerado no servidor, com posições fixas iguais aos diagramas de `02-regras.md` | Vizinhos são clicáveis (htmx); os mesmos movimentos aparecem como botões, para funcionar sem JavaScript e com leitores de tela. |
| Ações proibidas | Botões sempre habilitados | Uma ação inválida é recusada com a explicação da regra (seção 6.3/6.4) — o erro faz parte do aprendizado. |
| Navegação | Menu superior fixo em todas as telas (Início, Jogar, Resolver, Resultados, Instruções; Sair à direita), com o item atual marcado | Padrão de navegação global: o jogador sempre sabe onde está e alcança qualquer seção em um clique. |
| Hierarquia de botões | Um botão principal (preenchido) por tela; secundários com contorno; Desfazer discreto; ações destrutivas em vermelho, afastadas da principal e com confirmação ("Reiniciar fase"; "Sair" abre uma tela de confirmação) | Deixa claro qual é o próximo passo e evita perder progresso por engano. |
| Posição das ações | Controles junto do que controlam: o formulário de ordenação acima do lote; as ações da fila e da pilha dentro de cada painel; no mapa, painel lateral com estado, movimentos e caminho | Reduz a distância entre a ação e o efeito e evita rolar a página para agir. |
| Animação das estruturas (bônus, seção 18) | Dentro das fases, no modelo da AVL da Fase 4: a cada ação ou passo o servidor redesenha a estrutura e o que mudou aparece em destaque, com animação só em CSS (desligada com "reduzir movimento") | A animação fica junto da ação que a provoca, sem uma tela à parte. A busca passo a passo não guarda estado na sessão: cenário, algoritmo e passo vão no endereço. Com JavaScript: elementos marcados com `data-flip` deslizam da posição antiga à nova (técnica FLIP: a evidência voa da fila para a pilha, os nós da AVL se movem nas rotações, a árvore de busca se reorganiza), e "▶ Reproduzir" com velocidade avança a busca sozinho (Fase 4 e busca passo a passo). |
| Separação | `web/` só apresenta; regras em `game/`, estruturas e algoritmos em `core/` | Seção 12 do enunciado. A web não altera estado sem passar pelas classes de jogo. |

## 2. Organização do código

| Módulo | Conteúdo |
|---|---|
| `web/app.py` | Cria o app (cabeçalhos locais) e registra as rotas de cada tela. |
| `web/sessao.py` | Uma partida em memória por sessão; acesso às fases (campanha sem volta). |
| `web/componentes.py` | Página, menu superior, barra da partida (analista, progresso dos selos, reiniciar), fala da ÍRIS, mensagens, formulários com htmx, formatação de estados e chaves. |
| `web/paineis.py` | Painéis reaproveitados: registros e ordenação (Fases 1 e 5), triagem com as estruturas animadas (2 e 5), mapa (3 e 5) e tabela do solver (5 e Resolver). |
| `web/mapa_svg.py` | Desenho do mapa: posições fixas nos mapas do jogo e em camadas (distância a partir da partida) nos mapas do editor. |
| `web/avl_svg.py` | Desenho da árvore AVL do cofre (Fase 4), com destaques por passo e caminho de consulta. |
| `web/busca_svg.py` | Desenho da árvore de busca (deitada, raiz à esquerda) até um passo, com o nó expandido, os novos, a fronteira e o caminho da solução. |
| `web/narrativa.py` | Falas da ÍRIS (abertura, fases, etapas da Fase 5, final) e a explicação BFS × DFS × A*. |
| `web/telas/` | Menu e progressão; Fases 1–3; Fase 4; Fase 5; Resolver, Resultados e Instruções; busca passo a passo (rota `/busca`); editor de mapas (rotas `/editor/…`). |

## 3. Telas

- **Início (RF01)**: apresentação do jogo (história em um parágrafo, as cinco fases e como funciona) e chamada principal para Começar ou Continuar a partida. A abertura completa da ÍRIS fica só em Nova partida, para não repetir a história. O menu superior dá acesso a Jogar, Resolver, Resultados, Instruções e Sair.
- **Nova partida**: abertura da ÍRIS terminando no próximo passo (começar pela Fase 1) e codinome opcional, com a explicação de para que serve e do valor padrão. Com uma partida em andamento, um aviso diz em que fase ela está e que será descartada; o botão vira "Começar nova partida", pede confirmação, e há um botão "Continuar na Fase n". A seed não aparece para o jogador: é fixa (42) dentro do jogo, para os dados serem reproduzíveis nos testes e no relatório.
- **Editor (bônus, seção 18)**: monta mapas novos sem alterar o código, a partir de um modelo (Fase 3, Fase 5 ou mínimo). À esquerda, o mapa desenhado e o diagnóstico (problemas de estrutura, falta de créditos, destino inalcançável ou "mapa com solução"); à direita, partida, chegada e créditos, a tabela de sistemas e os canais. Abaixo, a tabela BFS × DFS × A*, "Testar o mapa" (área de testes com o mapa clicável, como na Fase 3) e salvar ou carregar em JSON. Não mexe na partida.
- **Barra da partida (RF02)**: analista, progresso dos cinco selos (fase atual em destaque) e "Reiniciar fase", com confirmação.
- **Sair**: confirma antes de encerrar a partida.
- **Fase 1**: tabela do lote, critério (até 3 campos) e algoritmo; métricas, V1, V2 e dica de
  estabilidade. Os seletores de critério são dinâmicos (htmx, rota `/ordenacao/criterios`): um
  campo escolhido some dos outros seletores e cada critério só abre depois do anterior; o
  formulário mantém a última escolha. Sem JavaScript, o servidor recusa campos repetidos.
- **Fase 2**: painel "Custódia esperada" (calculado por R1 e R2, com progresso e próxima
  evidência em destaque); fila (frente à esquerda), pilha (topo em cima), custódia e quarentena (listas
  duplamente ligadas com cabeça, cauda, ⇄ e ∅); a cada ação, a evidência que saiu encolhe no lugar de
  onde saiu e a que chegou surge em destaque, com a legenda e a operação feita
  (`fila.dequeue() → pilha.push(E1)`); seis ações (incluindo Desfazer, com o tamanho do histórico);
  mensagens de recusa e de impasse.
- **Fase 3**: mapa, painel com os quatro componentes do estado (seção 7.3), caminho, Desfazer;
  avisos de trecho repetido e de impasse. As pistas ficam ocultas até serem coletadas.
- **Fase 4**: três etapas numeradas. (1) Monte a chave: caixas com a explicação de cada
  componente, prévia que compara situações parecidas e diz se ficam com a mesma chave (atualizada
  por htmx a cada marcação) e o mapa da Fase 3 só para consulta. (2) Acompanhe a exploração:
  "Próximo passo"/"Executar tudo", contadores com a legenda de novo, repetido, colisão e rotação, a
  árvore AVL do cofre como estava naquele passo (em SVG, com "Como ler um nó"), a situação de onde
  a ÍRIS sai, as situações novas com chave e resposta do cofre, e a fila animada (a situação que saiu
  da frente e as que entraram no fim); ao final, fala da ÍRIS,
  métricas e registro de rotações (subárvore antes/depois). (3) Consulte o cofre: o caminho da
  busca é destacado na árvore. Um quadro "Objetivo da fase" marca as duas exigências do selo.
- **Fase 5**: escolha do lote por cartões (registros com alerta, laudos a coletar, rota mínima e
  nível de desafio); trilha das etapas; cada etapa reaproveita o painel da fase correspondente; o
  relatório tem as seis seções, a tabela BFS × DFS × A*, a busca passo a passo e o veredito C1–C6
  (divergências escritas por extenso, como "1 identificador duplicado"). Com o último selo, um quadro
  "E agora?" leva a Resultados, Resolver, Editor e Nova partida, e o botão do Início passa a ser
  "Ver o relatório final".
- **Busca passo a passo** (relatório da Fase 5 e Resolver): BFS, DFS ou A* (fila de prioridade com a
  nota f = g + h de cada situação); "Próximo passo", "+10
  passos", "Executar tudo" e "Recomeçar"; a árvore de busca cresce a cada passo (expandida, novas,
  na fronteira e, no fim, a solução), ao lado da fila da BFS ou da pilha da recursão da DFS, com uma
  frase dizendo o que aconteceu no passo.
- **Resolver**: sem campos; informa que usa os mesmos dados da partida e a zona que analisará na
  Fase 5, e um único botão, "Executar o modo automático". O resultado traz a tabela das
  cinco fases (estratégia, estados explorados, tempo, selo; cada fase é um link para o seu
  quadro), um quadro por fase sempre visível (selo, como resolveu e a lista numerada de jogadas com
  a resposta do jogo), a comparação BFS × DFS × A* nos mapas das Fases 3 e 5 (métricas RF10 e busca passo a passo) e o
  relatório de consistência da Fase 5.
- **Resultados**: progresso da partida e medição de desempenho das ordenações.
- **Instruções**: objetivo, resumo de cada fase, regras gerais (incluindo Desfazer, recusas e impasse) e
  o que fazem os outros menus (Resultados, Resolver e Editor).

**Conteúdo recolhido.** Tabelas longas e árvores ficam em um componente expansível único
(`expansivel`): cabeçalho com borda, seta, um resumo do que há dentro (por exemplo, "45 estados
descobertos, 45 explorados") e a indicação "Mostrar"/"Ocultar" à direita. O que a pessoa precisa
ler para entender o resultado (jogadas, veredito) nunca fica recolhido.
