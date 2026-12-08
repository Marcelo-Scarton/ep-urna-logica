# Urna Lógica: O Enigma da Eleição de Verídia

**Relatório técnico** — Exercício Programa de Estruturas de Dados e Análise de Algoritmos
Mestrado Profissional em Computação Aplicada — IPT

Autor: Marcelo Euzebio Scarton · Data: 05/12/2026 (revisto em 07/12/2026)

> Verídia, seus locais, registros, códigos e opções são inteiramente fictícios. O jogo não
> representa nenhuma eleição, pessoa, partido ou resultado real.

---

## 1. Resumo do jogo e objetivo

*Urna Lógica* é um jogo de lógica e auditoria de dados para navegador. O jogador, um Analista de
Integridade de Dados, é guiado pela ÍRIS, o sistema de apoio da Comissão Independente de
Verificação. Uma **falha de sincronização** — técnica, nunca fraude — embaralhou os registros da
apuração simulada de Verídia, derrubou conexões da rede de auditoria e fragmentou a trilha de
processamento. A missão é recuperar **cinco selos de auditoria**, um por fase, e abrir o **Cofre
de Verificação**.

Cada fase é um enigma que só se resolve com uma estrutura de dados ou um algoritmo da disciplina:

| Fase | Enigma | Conteúdo central | Selo |
|---|---|---|---|
| 1 — O Arquivo Embaralhado | Ordenar o lote por zona → seção → horário sem perder registros | Bubble, Merge e Quick Sort; chave composta; estabilidade | Ordem |
| 2 — A Central de Triagem | Montar a lista de custódia pelas regras de assinatura e horário | Fila, pilha e lista ligada; desfazer | Custódia |
| 3 — O Mapa das Seções | Chegar ao Centro de Validação com as pistas exigidas e os créditos disponíveis | Grafo, estados, DFS recursiva (impasse) | Rota |
| 4 — O Cofre dos Estados | Montar a chave de estado que não confunde situações diferentes | Árvore AVL, chave canônica, BFS | Memória |
| 5 — A Auditoria Final | Integrar tudo: lote → conferência → triagem → rota → solver → relatório | Todas as anteriores; BFS × DFS × A* | Verificação |

Além da campanha, o menu **Resolver** é o modo automático: a ÍRIS joga as cinco fases sozinha, com
os mesmos dados da partida, resolvendo cada uma por busca, e mostra as jogadas, as métricas, as árvores de
busca e a comparação BFS × DFS × A* nos mapas das Fases 3 e 5. O menu **Editor** (bônus) monta mapas
novos, verificados pelo mesmo solver, sem alterar a campanha. O jogo pode ser jogado em
https://ep-urna-logica.onrender.com; as capturas da seção 2.3 foram feitas nesse endereço.

## 2. História, fases, regras e condições de vitória

### 2.1. Narrativa e neutralidade

A ÍRIS abre o jogo explicando a falha e a missão, e abre cada fase explicando **o que será
verificado** — a narrativa serve para ensinar as regras, não para decorar. As cinco opções de voto
são números de 1 a 5, sem nomes, sem voto em branco e sem ranking: o relatório final apresenta os
totais por opção na ordem do código, e a ÍRIS repete que a auditoria verifica a consistência dos
dados, não o resultado.

### 2.2. Regras gerais

- **Campanha sequencial, sem volta**: só se avança com o selo da fase atual.
- **Reiniciar fase** recomeça apenas a fase atual e remove o selo dela; **nova partida** volta à
  Fase 1 sem selos.
- **Seed** fixa (42) e interna: a mesma seed reproduz lotes, embaralhamentos e divergências nos testes e no relatório; o jogador não a vê.
- **Desfazer** nas Fases 2 e 3 (e no mapa da Fase 5), sempre por uma pilha de histórico.
- **Créditos de acesso** (a "energia"): cada travessia de canal custa 1 crédito.
- Toda ação inválida é **recusada com mensagem** e não altera nenhuma estrutura.

### 2.3. Fases

**Fase 1.** Lote de 15 registros embaralhados pela seed. O jogador monta um critério de até três
campos e escolhe o algoritmo. A lista não volta ao estado embaralhado entre ordenações, de modo que
o jogador pode ordenar em passadas sucessivas (horário, depois seção, depois zona). A auditoria
verifica **V1 — integridade** (mesmos registros, nenhum perdido ou duplicado) e **V2 — ordem**
(zona, seção, horário estritamente crescentes). *Enigma:* passadas sucessivas só funcionam com
algoritmos **estáveis**; com o Quick Sort a ordem anterior se perde, e a ÍRIS explica por quê.
O gerador garante os casos que tornam o enigma observável (mesmo horário em zonas diferentes; mesma
zona e seção). *Vitória:* V1 e V2 verdadeiras.

![Fase 1: três passadas com Merge Sort (horário, seção, zona); o lote é aceito e o selo é conquistado.](figuras/telas/fase1.png)
*Fase 1: três passadas com Merge Sort (horário, seção, zona); o lote é aceito e o selo é conquistado.*

**Fase 2.** Evidências E1–E6 (horário do lacre e assinatura) chegam numa **fila**. Regras:
**R1** — só assinaturas válidas entram na custódia; inválidas vão para a quarentena; **R2** — a
custódia segue a ordem do horário. A sequência E2 → E4 → E1 → E6 não está no código: decorre de R1
e R2. Evidências que chegam antes da vez esperam numa **pilha**. O jogo detecta **impasses**:
uma válida com horário anterior ao fim da custódia, ou uma válida sob outra válida de horário
posterior na pilha. *Vitória:* fila e pilha vazias e custódia com todas as válidas.

![Fase 2: a E1 saiu do topo da pilha para o fim da custódia (lista duplamente ligada, com cabeça, cauda e ⇄); a operação aparece em notação de código.](figuras/telas/fase2.png)
*Fase 2: a E1 saiu do topo da pilha para o fim da custódia (lista duplamente ligada, com cabeça, cauda e ⇄); a operação aparece em notação de código.*

**Fase 3.** Mapa de 8 sistemas e 10 canais (grafo não dirigido). O Centro de Validação (F) exige a
credencial de autenticação, que está na Unidade Leste (D), um beco sem saída; o Arquivo Oeste (G)
exige o registro de sequência, que está na Unidade Oeste (E). As pistas ficam ocultas até serem
coletadas. O jogador tem 6 créditos. Cada movimento passa por **M1** (existe canal), **M2** (porta
liberada) e **M3** (créditos suficientes). Rotas válidas: leste (5 créditos) e oeste (6). Após cada
movimento, uma **DFS recursiva** verifica se ainda existe rota; se não, o jogo avisa o impasse.
*Vitória:* entrar em F.

![Fase 3: depois de buscar a credencial em D, o jogador está em H com 2 créditos; a porta de F já aparece liberada (✓).](figuras/telas/fase3.png)
*Fase 3: depois de buscar a credencial em D, o jogador está em H com 2 créditos; a porta de F já aparece liberada (✓).*

**Fase 4.** A ÍRIS explora o mapa da Fase 3 com **BFS** e guarda cada estado num cofre — uma
**árvore AVL** — pela chave que o jogador monta (posição, pistas, créditos, portas). Se a chave já
estiver no cofre com o mesmo estado, é um **repetido**; com estado diferente, uma **colisão**: a
chave confundiu duas situações e a ÍRIS descarta uma que deveria explorar. Com chave só de
posição, o estado "H sem autenticação" ocupa a chave de "H com autenticação" e a rota não é
encontrada — o enigma da seção 8.2. Antes de explorar, uma prévia mostra pares de situações reais do mapa
(mesma posição, com e sem a autenticação; mesma posição e pistas, com 3 e com 1 crédito) e a chave
que cada uma receberia, avisando quando a chave as confunde. A exploração pode ser vista passo a
passo, com a árvore AVL redesenhada a cada passo. *Vitória:* rota
encontrada com zero colisões e duas consultas ao cofre (um estado visitado e um nunca visitado).

![Fase 4 com a chave só de posição: no passo 7 o cofre tem 7 nós e já registrou 10 colisões (em vermelho, situações diferentes com a mesma chave); a rota não é encontrada.](figuras/telas/fase4.png)
*Fase 4 com a chave só de posição: no passo 7 o cofre tem 7 nós e já registrou 10 colisões (em vermelho, situações diferentes com a mesma chave); a rota não é encontrada.*

**Fase 5.** Pipeline: (1) o jogador escolhe o lote de uma zona, vendo antes o tamanho do desafio
(laudos a coletar e rota mínima de cada lote); o lote de 10 registros traz 3 opções
inexistentes e 1 identificador duplicado (uma cópia reenviada pela falha); (2) organiza o lote como
na Fase 1 e o jogo **confere** cada registro; (3) cada divergência vira evidência — a cópia tem
assinatura inválida, o código corrompido é autêntico — e a triagem segue as regras da Fase 2;
(4) o Centro de Validação exige o laudo de cada seção com evidência na custódia, num mapa de 12
sistemas e 16 canais, com créditos = custo mínimo (calculado por BFS) + 2; (5) o solver executa BFS
e DFS (e, como bônus, o A\*) no mesmo cenário; (6) o relatório refaz do zero as verificações **C1–C6** e emite o veredito.
*Vitória:* "Trilha consistente".

![Fase 5: no relatório final, a busca passo a passo do A* (passo 10 de 15), com a fila de prioridade ordenada pela nota f = g + h e a árvore de busca crescendo.](figuras/telas/fase5-busca.png)
*Fase 5: no relatório final, a busca passo a passo do A\* (passo 10 de 15), com a fila de prioridade ordenada pela nota f = g + h e a árvore de busca crescendo.*

## 3. Modelagem dos dados, do grafo e dos estados

### 3.1. Registro e evidência

`Registro` (`core/registro.py`): `id_registro` (`VR-0001`), `zona`, `secao`, `opcao`, `timestamp`
(segundos desde 00:00), `status` (PENDENTE, CONFERIDO, DIVERGENTE) e `motivo` (ID_DUPLICADO,
OPCAO_INEXISTENTE). A validação tem **dois níveis**: na criação, só o formato (identificador
malformado ou horário impossível são rejeitados com `ValueError`); na conferência da auditoria, as
regras do domínio (opção fora de 1–5, identificador repetido), que **marcam** o registro como
divergente em vez de rejeitá-lo. Os lotes são vetores (`list`) de registros.

`Evidencia` (`core/evidencia.py`), imutável, serve às Fases 2 e 5: identificador próprio, horário
do lacre, assinatura e, na Fase 5, o registro e a seção de origem.

### 3.2. Grafo

Vértices (`Vertice`: id, nome, pista coletada ao entrar, pistas exigidas para entrar) e arestas
(`Aresta`: origem, destino, custo = 1). Representação por **lista de adjacência**: os mapas são
esparsos (10 de 28 e 16 de 66 arestas possíveis) e a operação mais frequente da BFS/DFS é percorrer
vizinhos, O(grau) na lista contra O(V) na matriz. Os vizinhos ficam em ordem alfabética, o que torna
a ordem de visita reproduzível e testável. A montagem recusa aresta para vértice inexistente, laço e
aresta repetida. O mapa é um grafo **explícito**; o espaço de estados, sobre o qual as buscas
operam, é **implícito** (vizinhos gerados sob demanda pelas regras).

### 3.3. Estado e chave

`Estado` (`core/estado.py`) é imutável: `posicao`, `pistas` (conjunto) e `creditos`. As **portas
liberadas** são calculadas a partir das pistas, por isso não precisam estar na chave — a Fase 4
permite incluí-las para o jogador constatar que nada muda. A **chave canônica** é a tupla
`(posição, pistas em ordem alfabética, créditos)`: tupla e não texto, porque em texto "10" < "2";
pistas ordenadas, porque o conjunto não tem ordem.

A classe `RegrasDeMovimento` é o **único** lugar onde M1–M3 são verificadas: o modo manual, a
verificação de impasse, a exploração da ÍRIS, o solver e a validação de rotas passam por ela.

## 4. Arquitetura do software e divisão dos módulos

Python 3.12 gerenciado por **uv** (versões fixadas em `uv.lock`); interface web com **FastHTML**.
Três camadas com dependência em um só sentido (`web` → `game` → `core`), atendendo à separação
entre regras, estruturas, algoritmos, interface e dados de entrada (seção 12):

| Camada | Módulos | Responsabilidade |
|---|---|---|
| `core/` | `pilha`, `fila`, `fila_prioridade`, `lista_ligada`, `avl`, `no`, `ordenacao`, `grafo`, `estado`, `busca`, `cofre`, `registro`, `evidencia`, `gerador`, `mapas`, `medicao`, `resultado` | Estruturas de dados e algoritmos, sem conhecer o jogo |
| `game/` | `fase1`…`fase5`, `organizacao`, `triagem`, `navegacao`, `auditoria`, `solver`, `busca_passo_a_passo`, `jogador_automatico`, `editor`, `jogo` | Regras das fases, mecânicas compartilhadas, campanha e solver |
| `web/` | `app`, `sessao`, `componentes`, `paineis`, `mapa_svg`, `avl_svg`, `busca_svg`, `narrativa`, `telas/` | Apresentação; nenhuma regra |

Mecânicas compartilhadas evitam duplicação: `OrganizadorDeLote` (Fases 1 e 5), `Triagem` (2 e 5),
`NavegacaoNoMapa` (3 e 5) e `Busca` (impasse, ÍRIS e solver). A interface funciona offline: o htmx
é servido pelo projeto e todo formulário também funciona sem JavaScript; o único script próprio é de
apresentação (seção 6.5).

Execução: `uv run urna` (abre em http://127.0.0.1:5001) e `uv run pytest`. O jogo também está
publicado em https://ep-urna-logica.onrender.com (Render, plano gratuito: o serviço dorme após 15 minutos sem acesso, o
primeiro acesso seguinte leva cerca de um minuto e as partidas em andamento, guardadas em
memória, se perdem).

## 5. Implementação das estruturas de dados

Todas são implementações próprias, sem bibliotecas prontas.

| Estrutura | Implementação | Operações e custo | Uso no jogo |
|---|---|---|---|
| Vetor de registros | `list` de `Registro` | acesso O(1) | Lotes das Fases 1 e 5; entrada das ordenações |
| Pilha | Nós encadeados; ponteiro para o topo | `push`, `pop`, `peek`, `is_empty`: O(1) | Pilha temporária e histórico (Fase 2); histórico de estados (Fase 3); percurso em ordem da AVL |
| Fila | Nós encadeados; ponteiros para início e fim | `enqueue`, `dequeue`, `peek`, `is_empty`: O(1) | Fila de entrada (Fase 2); BFS |
| Lista duplamente ligada | Nós com `anterior` e `proximo`; início, fim, tamanho | Pontas O(1); meio O(n), percorrendo pela ponta mais próxima | Custódia e quarentena |
| Árvore AVL | Nó com chave, valor, filhos e altura | Busca (com caminho) e inserção O(log n); 4 rotações | Cofre de estados visitados (Fase 4, solver, impasse) |
| Fila de prioridade (bônus) | Heap mínimo num vetor; pai em (i − 1) // 2 | `inserir`, `remover_menor`: O(log n); `consultar_menor`: O(1); empate sai na ordem de chegada | Fronteira do A* (comparação do solver) |

Decisões relevantes:

- **Lista duplamente ligada**: o Desfazer da custódia remove do fim; com encadeamento simples isso
  custaria O(n). Toda remoção passa por um único método que religa vizinhos e extremidades.
- **Estrutura vazia**: remover de pilha, fila ou lista vazia lança `EstruturaVaziaError`, uma
  exceção prevista e documentada; a camada de jogo consulta `is_empty()` e transforma o caso em
  mensagem ao jogador. Assim as estruturas servem também à BFS e à DFS, onde mensagem não faz
  sentido.
- **Fila e pilha registram o tamanho máximo** atingido, métrica pedida na seção 15.1.
- **AVL**: fator de balanceamento = altura(esquerda) − altura(direita); folha tem altura 1. A
  inserção é recursiva e rebalanceia na volta (casos LL, RR, LR, RL). A árvore conta as rotações e,
  opcionalmente, registra cada uma com cópias da subárvore antes e depois (exibidas na Fase 4).
  Chave existente não é reinserida: a inserção devolve o valor guardado, e o cofre classifica
  repetido ou colisão. Remoção não foi implementada: o jogo nunca remove estados.
- **Desfazer da fila** (Fase 2): a fila não permite inserir na frente; para devolver uma evidência,
  ela é reconstruída com a evidência primeiro — O(n), com n ≤ 10.

<!-- incluir: docs/06-evidencia-avl.md -->

## 6. Implementação e comparação dos algoritmos

### 6.1. Ordenação

Os três algoritmos herdam de `Ordenador`, que copia a entrada, mede o tempo e conta
**comparações** (cada comparação de chaves) e **movimentações** (cada escrita no vetor: troca = 2,
cópia do Merge = 1). A chave de cada elemento é calculada uma vez antes de ordenar, o que não muda
as contagens e reduziu o tempo do Bubble Sort com 5 000 registros de ~18 s para ~4 s.

- **Bubble Sort**: estável (troca só se estritamente maior) e com parada antecipada.
- **Merge Sort**: recursivo top-down, estável (no empate, toma a metade esquerda); caso-base com 0
  ou 1 elemento.
- **Quick Sort**: pivô do meio, partição de Hoare e recursão sempre na parte menor. O pivô do meio
  evita o pior caso em entradas ordenadas ou invertidas; Hoare distribui bem chaves repetidas (onde
  Lomuto degrada); a recursão na parte menor limita a profundidade a O(log n), longe do limite de
  recursão do Python. **Não é estável** — o que é o enigma da Fase 1.

Os três produzem o mesmo resultado em 10 lotes aleatórios de 200 registros; um caso concreto de
três elementos demonstra a instabilidade do Quick Sort.

### 6.2. BFS e DFS

`Busca` (`core/busca.py`) é genérica sobre um `ProblemaDeBusca` (estado inicial, objetivo,
sucessores e chave), o que permitiu testar primeiro num grafo pequeno e depois no mapa do jogo.

- **BFS** iterativa com a fila própria. Explora em níveis; por isso a primeira rota encontrada tem
  o menor número de arestas, que é o menor custo **porque todos os canais custam 1**. Num grafo
  ponderado isso não valeria.
- **DFS** recursiva. Caso-base de sucesso: o estado é o objetivo. Caso-base de falha: nenhum
  sucessor ainda não visitado (inclui créditos esgotados). Chamada recursiva: uma por sucessor
  válido, em ordem alfabética. Para na primeira solução, que prova que a trilha existe mas não é
  necessariamente a mais curta.
- **Controle de visitados**: o cofre AVL, nas duas buscas. Cada estado é registrado ao ser
  descoberto, de modo que nenhum estado é expandido duas vezes.
- **Árvore de busca** (seção 9.2): cada nó guarda o estado, o pai e a ação; o caminho é
  reconstruído seguindo os pais. A interface mostra a árvore crescendo passo a passo, com a
  fronteira e, no fim, a solução em destaque (seção 6.5).

**Por que DFS para o impasse e BFS para a ÍRIS?** O impasse pergunta apenas "ainda existe alguma
rota?": a DFS pode parar na primeira e guarda só o caminho atual; mostrar a rota mais curta
entregaria a solução. Na Fase 4, a BFS explora em níveis, o que torna previsível o que o jogador
observa passo a passo. No solver, as duas são executadas e comparadas.

### 6.3. Solver

O solver (`game/solver.py`) monta o cenário e executa BFS e DFS (e, como bônus, o A* da seção 6.4) com as mesmas `RegrasDeMovimento`
do modo manual; não há solução paralela nem resposta fixa. A rota do jogador é revalidada movimento
a movimento pelas mesmas regras (verificação C5).

O modo automático (`game/jogador_automatico.py`) estende o solver à partida inteira. Para as fases
que não são de mapa, ele define problemas de busca sobre as próprias jogadas, com a mesma interface
`ProblemaDeBusca` e a mesma BFS com cofre AVL: na ordenação, cada sucessor é uma cópia do lote
depois de uma ordenação aceita (critério × algoritmo); na triagem, uma cópia da triagem depois de
uma ação aceita por R1/R2. Na Fase 4, tenta as chaves de estado da menor para a maior até a
exploração não ter colisões. A solução encontrada é então jogada em uma partida separada pelos
métodos do modo manual, de modo que cada ação passa pelas mesmas validações; um teste troca a regra
de custódia por uma que recusa tudo e confirma que a partida automática para na Fase 2, sem selo.

### 6.4. Bônus: heurística A* comparada com BFS e DFS (seção 18)

Como extensão, o solver executa também o **A\***, sem substituir a BFS e a DFS exigidas: o modo
automático continua jogando a rota da BFS, e as Fases 1 a 4 não mudam. O A* (`BuscaAEstrela`, em
`core/busca.py`) é mais uma subclasse de `Busca`, com as mesmas regras, o mesmo problema e o mesmo
cofre. A diferença é a fronteira: uma **fila de prioridade** própria (heap mínimo,
`core/fila_prioridade.py`) que entrega sempre a situação de menor nota **f = g + h**, em que g são os
créditos já gastos e h é a estimativa do mínimo que falta.

A heurística (`ProblemaDoMapa.estimativa`) mede canais no grafo, calculados uma vez por BFS própria:
sem pistas pendentes, é a distância até o Centro de Validação; com laudos exigidos ainda não
coletados, é o maior valor de "ir até o laudo e dele até o destino". O caminho real precisa fazer
essas passagens com mais restrições (créditos e portas), então nunca é mais curto: a estimativa é
**admissível** e a rota do A* é a mínima. Os testes conferem isso diretamente, comparando a
estimativa com o custo real de cada estado alcançável em seis cenários.

Um detalhe permitiu manter o controle de visitados das outras buscas, que registra o estado no cofre
ao descobri-lo: no jogo, os créditos fazem parte do estado, então cada estado só pode ser alcançado
com um único custo (créditos iniciais − créditos restantes). Não existe "o mesmo estado por um
caminho mais barato", caso que obrigaria o A* a registrar só ao expandir.

O A* aparece na tabela do solver (relatório da Fase 5 e Resolver), na fala da ÍRIS e na busca passo a
passo, que mostra a fila de prioridade com a nota de cada situação (por exemplo,
`H ∅ · 8cr · f = 2 + 6 = 8`). Resultados na seção 8.

### 6.5. Bônus: visualização animada das estruturas (seção 18)

Dos itens de extensão da seção 18, foi implementada a **visualização animada da fila, da pilha, da
lista ligada, da AVL e da árvore de busca**. Ela fica dentro das próprias fases, no mesmo modelo da
AVL da Fase 4: a cada ação ou passo, o servidor redesenha a estrutura, e o que mudou aparece em
destaque e animado (só com CSS; com "reduzir movimento" ativado no sistema, sem animação).

| Onde | Estrutura | O que se vê a cada ação ou passo |
|---|---|---|
| Fases 2 e 5 (triagem) | Fila, pilha e listas duplamente ligadas (custódia e quarentena) | A evidência que saiu encolhe no lugar de onde saiu e as outras andam uma posição; a que chegou surge em destaque. As listas mostram cabeça, cauda, os ponteiros ⇄ e ∅ nas pontas. Uma linha mostra a operação feita nas estruturas, por exemplo `fila.dequeue() → pilha.push(E1)`; no Desfazer, `historico.pop() → …`. |
| Fase 4 | Árvore AVL e fila da BFS | A AVL é redesenhada a cada passo, com os nós novos surgindo e as rotações marcadas. A fila mostra a situação que saiu da frente e as que entraram no fim. |
| Fase 5 (relatório) e Resolver | Árvore de busca, fila da BFS, pilha da recursão da DFS e fila de prioridade do A* | "Próximo passo", "+10 passos", "Executar tudo" e "Recomeçar", com BFS, DFS ou A*. A árvore cresce nó a nó, com a situação expandida, as novas e as que esperam na fronteira em destaque e, no último passo, o caminho da solução. Ao lado, a fila ou a pilha, com o que entrou e o que saiu. Na DFS, as chamadas que terminam (backtracking) saem da pilha. |

A busca guarda, em cada passo registrado, quantos nós a árvore tinha ao fim dele
(`PassoDeBusca.descobertos`). Com isso, `BuscaPassoAPasso` recorta qualquer quadro do registro de
uma única execução: a árvore até o passo, os nós novos, o nó expandido e a fronteira. Os testes
conferem que a árvore só cresce, que todo nó novo se liga a um nó já desenhado, que a ordem dos nós
expandidos é a ordem de visita, e que o último quadro é a árvore e a solução da busca completa. O
visualizador não guarda nada na sessão: cenário, algoritmo e passo vão no endereço, e a busca é
refeita a cada clique, em poucos milissegundos. A árvore fica deitada (raiz à esquerda), porque tem
no máximo 10 níveis mas até 150 folhas.

Um pequeno script (`web/static/animacoes.js`), só de apresentação, completa a animação: a cada troca
de quadro, o que mudou de lugar desliza da posição antiga até a nova (técnica FLIP), de modo que a
evidência voa da fila para a pilha e os nós da AVL se movem durante as rotações. O botão
"▶ Reproduzir", com velocidade lenta, normal ou rápida, avança sozinho a exploração da Fase 4 e a
busca passo a passo. O script não calcula nada do jogo; sem JavaScript, tudo funciona igual, só sem
o movimento.

### 6.6. Bônus: editor de mapas (seção 18)

O item "editor de fases" da seção 18 pede montar novos mapas e enigmas sem alterar o código. O
editor (menu **Editor**) monta mapas: sistemas, canais, a pista que cada sistema oferece, as pistas
que cada porta exige, partida, chegada e créditos. O enigma é o próprio mapa, isto é, quais pistas
abrem quais portas. Ele fica fora da campanha: a partida, as cinco fases e o Resolver não mudam.

| Parte | Como funciona |
|---|---|
| Dados | `MapaEditado` guarda o mapa como dados simples e o salva e carrega em JSON (download e envio de arquivo, ou texto colado). Modelos: o mapa da Fase 3, o da Fase 5 e um mapa mínimo. |
| Estrutura | `MapaEditado.montar()` monta o `Grafo` do jogo e lista todos os problemas: identificador inválido ou repetido, canal para sistema inexistente, canal repetido ou laço, porta que exige uma pista que nenhum sistema oferece, partida ou chegada inexistentes ou iguais, créditos fora de 1 a 30. |
| Solução | Com a estrutura correta, o próprio solver (BFS, DFS e A*, com as `RegrasDeMovimento` do jogo) procura a rota com os créditos definidos. Sem rota, o editor refaz a BFS com créditos de sobra para dizer se faltam créditos (e quanto custa a rota mínima) ou se o destino é inalcançável, por exemplo uma porta cuja pista fica atrás dela. |
| Testes | Um mapa com solução pode ser percorrido na área de testes, com `NavegacaoNoMapa`, a mesma das Fases 3 e 5. Qualquer mudança no mapa fecha a área de testes. |
| Desenho | Os mapas do jogo mantêm as posições fixas. Um mapa com outros sistemas é desenhado em camadas: a coluna de cada sistema é sua distância em canais a partir da partida (uma BFS no grafo), e os inalcançáveis ficam numa última coluna, à vista. |

O editor é guardado por sessão, em memória, separado da partida (`RepositorioDeEditores`).

![Editor de mapas: o modelo da Fase 3 verificado (rota mínima de 5 com 6 créditos), com sistemas, canais e créditos editáveis ao lado.](figuras/telas/editor.png)
*Editor de mapas: o modelo da Fase 3 verificado (rota mínima de 5 com 6 créditos), com sistemas, canais e créditos editáveis ao lado.*

## 7. Estratégia e resultados dos testes

**Estratégia.** Testes automatizados com pytest, em três níveis: (1) **unidade**, para cada
estrutura e algoritmo isolados; (2) **regras de cada fase**, chamando as classes de jogo como o
jogador faria; (3) **integração**, com o modo manual e o solver no mesmo cenário e uma campanha
completa pela interface web. Além dos casos escritos à mão, há testes que comparam a lista ligada
com uma lista de referência em sequências aleatórias de operações e que verificam as invariantes da
AVL (alturas, balanceamento, ordem) em 1 000 inserções aleatórias — capazes de revelar erros que
nenhum caso escolhido à mão previu. Toda aleatoriedade usa seed fixa.

**Resultado:** 646 testes, todos passando (`uv run pytest`).

| Módulo (seção 15) | Casos exigidos | Onde |
|---|---|---|
| Registros e vetor | Vazio, um registro, identificadores repetidos, carga válida, seed reproduzível | `test_registro`, `test_gerador`, `test_fase5` (duplicado tratado como divergência) |
| Ordenação | Já ordenado, inverso, repetidos, chave composta, vazio, um elemento; os três comparados | `test_ordenacao` (parametrizado pelos três algoritmos) |
| Pilha e fila | Vazia, um elemento, múltiplas operações, consulta, remoção em vazia, FIFO | `test_pilha_fila` |
| Fila de prioridade (bônus) | Vazia, um elemento, menor sai primeiro, empate na ordem de chegada, 300 operações aleatórias contra ordenação | `test_fila_prioridade` |
| A* (bônus) | Mesmo custo da BFS explorando menos em seis cenários; heurística nunca acima do custo real de cada estado; rota válida pelas regras | `test_busca`, `test_busca_passo_a_passo` |
| Editor de mapas (bônus) | Modelos com solução; recusas explicadas; problemas de estrutura; falta de créditos e destino inalcançável (inclusive porta cuja pista fica atrás dela); JSON de ida e volta e inválido; área de testes pelas regras do jogo; mapas e partida do jogo intactos | `test_editor`, `test_web` |
| Lista ligada | Inserção e remoção no início/meio/fim, busca, vazia, inexistente | `test_lista_ligada` |
| Grafo | Vértice isolado, destino inalcançável, ciclos, caminhos alternativos, vizinhos repetidos | `test_grafo`, `test_busca` |
| BFS/DFS | Grafo pequeno com ordem de visita conhecida; caminho e estados visitados | `test_busca` |
| Estados e AVL | Mesma posição com pistas diferentes, chave duplicada, busca existente/inexistente, rotações | `test_estado`, `test_avl`, `test_cofre` |
| Regras do jogo | Jogada válida e inválida, porta bloqueada, pista coletada, energia insuficiente, reinício, conclusão | `test_fase1`…`test_fase5`, `test_jogo` |
| Integração | Jogar manualmente e resolver a mesma fase com o solver, respeitando as mesmas regras; as jogadas do roteiro de demonstração do README conquistam os cinco selos | `test_integracao`, `test_web` |

Falhas encontradas pelos testes e corrigidas durante o desenvolvimento (exemplos):

- A dica de estabilidade da Fase 1 aparecia também quando o erro era só um critério incompleto;
  passou a exigir ordenações sucessivas com algoritmo instável.
- A verificação V1 recusava qualquer identificador repetido, mas a duplicata da Fase 5 é legítima e
  precisa ser preservada; passou a comparar a contagem de cada identificador.
- A estimativa inicial de custo mínimo com as quatro seções (12) estava errada; a BFS encontrou uma
  rota de 10, e a documentação foi corrigida.
- A tela da Fase 5 recebia, na mudança de etapa, o retorno da etapa anterior; corrigido e coberto
  pelo teste de campanha completa.

## 8. Análise de complexidade e desempenho

### 8.1. Complexidade teórica × implementação

| Operação | Complexidade | Justificativa na implementação |
|---|---|---|
| Bubble Sort | O(n²) médio e pior; O(n) no melhor | Laço duplo; a parada antecipada faz uma passada em entrada ordenada (n − 1 comparações) |
| Merge Sort | Θ(n log n) em todos os casos; memória O(n) | log n níveis de divisão, cada um intercalando n elementos com cópias auxiliares |
| Quick Sort | O(n log n) esperado; O(n²) no pior caso | Pivô do meio e Hoare tornam o pior caso improvável nas entradas do jogo; profundidade O(log n) |
| Pilha, fila | O(1) | Só ponteiros de topo, início e fim |
| Lista dupla | O(1) nas pontas; O(n) no meio | Percorre no máximo n/2 nós a partir da ponta mais próxima |
| AVL: busca e inserção | O(log n) | Um caminho raiz–folha, altura ≤ 1,44·log₂(n + 2); rotações O(1) |
| BFS/DFS no grafo explícito | O(V + E) | Cada vértice entra uma vez; cada lista de adjacência é percorrida uma vez |
| BFS/DFS no espaço de estados | O(S · b · log S) | S estados, até b sucessores por estado (grau ≤ 4), cada um registrado na AVL em O(log S) |
| A* no espaço de estados | O(S · b · log S) no pior caso | Igual à BFS, com o heap (O(log S)) no lugar da fila; na prática expande só uma fração de S. As distâncias da heurística: uma BFS no grafo por vértice de origem, O(V · (V + E)), calculadas uma vez |
| Validação de rota | O(k · grau) | k movimentos, cada um verificando o canal na lista de adjacência |

O espaço de estados cresce com as condições: no limite, |V| × 2^(nº de pistas) × (créditos + 1).
Medido: 70 estados alcançáveis no cenário 1; 204, 343 e 482 no cenário 2 com 1, 2 e 4 laudos
exigidos. É por isso que a chave da AVL precisa incluir pistas e créditos, e que o controle de
visitados é indispensável: sem ele, a DFS revisitaria os mesmos estados por caminhos diferentes.

### 8.2. Evidência experimental

As tabelas abaixo são geradas por `uv run python scripts/gerar_metricas.py`, com ambiente, seed e
repetições registrados. Tempos são médias e variam entre execuções; as contagens são
determinísticas para a seed.

<!-- incluir: docs/05-metricas.md -->

### 8.3. Interpretação

- **Ordenação.** Ao multiplicar n por 4 (500 → 2 000), as comparações do Bubble Sort crescem ~16×
  (O(n²)), e as do Merge Sort ~5× (n log n). As contagens do Bubble ficam praticamente na previsão
  n(n−1)/2 em entrada aleatória. O Merge faz o mesmo número de escritas em qualquer entrada
  (n·log₂n, independentemente da ordem), enquanto o Bubble cai a n − 1 comparações e zero
  movimentações em entrada já ordenada. O Quick Sort faz mais comparações que o Merge, mas muito
  menos movimentações, e é o mais rápido em tempo — e, com pivô do meio, não degrada em entrada
  ordenada ou invertida.
- **Buscas.** A BFS sempre encontra o custo mínimo (5; 6; 8; 10), ao preço de manter uma fronteira
  maior (até 92 estados na fila) e de guardar mais estados no cofre. A DFS guarda só o caminho
  atual (fronteira = profundidade ≤ créditos) e, nos cenários 2a–2c, expandiu **menos** estados
  que a BFS (no cenário 1, 48 contra 45), mas suas rotas gastam toda a folga de créditos (por exemplo, A → B → A → B no início). Com
  créditos de sobra, a DFS chega a rotas de 30 travessias onde a BFS encontra 6 — motivo pelo qual
  a Fase 5 dá ao jogador apenas o custo mínimo + 2.
- **A\* (bônus).** Acha sempre o mesmo custo mínimo da BFS, expandindo de 6 a 8 vezes menos estados
  (7 contra 45 no cenário 1; 45 contra 330 no cenário 2c) e guardando menos no cofre. A heurística
  não usa créditos nem portas intermediárias, então é uma estimativa por baixo; ainda assim corta
  quase todos os desvios, porque mede a distância até o destino passando pelos laudos pendentes. No
  cenário 2b, o A* e a BFS acham rotas diferentes com o mesmo custo 8.
- **AVL.** Em todos os cenários a altura medida ficou abaixo do limite teórico 1,44·log₂(n + 2)
  (por exemplo, 414 estados com altura 10, limite 12,5), confirmando o custo logarítmico de busca e
  inserção.
- **Chave de estado.** A tabela da Fase 4 mostra o enigma de forma quantitativa: só posição ou
  posição + créditos produzem colisões e impedem a rota; posição + pistas encontra a rota "por
  sorte", com 21 colisões; a chave completa tem zero colisões. Acrescentar as portas não muda nada,
  porque elas derivam das pistas.

## 9. Uso de IAG e curadoria humana

A IAG (Claude Code) foi usada ao longo de todas as etapas, conforme o fluxo recomendado na seção
14.1: discussão de arquitetura e regras, especificação dos enigmas, modelagem, geração de código e
testes, depuração, métricas e redação. O trabalho seguiu o roteiro do enunciado etapa por etapa;
cada decisão de projeto foi proposta, discutida e aprovada antes de ser implementada, e cada etapa
foi concluída com testes executados, commit e registro nesta tabela.

Exemplos de curadoria crítica (detalhados no registro abaixo):

- Removi uma porta no canal H–D que a IAG havia inventado e que não estava no enunciado.
- Questionei o uso de BFS para detectar impasse; a decisão mudou para DFS recursiva, com
  justificativa.
- Propus redesenhar o mapa da Fase 3 (D como beco sem saída) para que o enigma da Fase 4 surgisse
  naturalmente no mesmo mapa.
- Recusei códigos de candidato de três dígitos, que coincidiriam com números reais.
- Pedi orientação a objetos, simplicidade e legibilidade, o que levou à refatoração das funções em
  classes coesas.
- Reduzi os tamanhos da medição de desempenho depois de ver que 5 000 registros levavam ~20 s.

O código gerado foi revisado sequencialmente, à medida que as etapas eram executadas em conjunto
com a IAG. Antes de qualquer implementação, foram feitas todas as definições técnicas e funcionais
(escopo, narrativa, regras de cada fase e modelo de dados) e traçado um plano em etapas, seguindo o
roteiro da seção 13 do enunciado. Cada etapa só foi encerrada depois de revisada, testada e
registrada nesta tabela.

<!-- incluir: docs/registro-iag.md -->

## 10. Dificuldades, limitações, melhorias e conclusão

### 10.1. Dificuldades e decisões

- **Interpretar o enigma da ordenação.** A leitura adotada é a da estabilidade: ordenações
  sucessivas só preservam o desempate com algoritmos estáveis. Isso exigiu que a lista não volte ao
  estado embaralhado entre ordenações e que o gerador garanta empates observáveis.
- **Custódia derivada de regras**, e não de uma sequência fixa no código, para que a Fase 5 pudesse
  reaproveitar as mesmas regras com evidências diferentes a cada seed.
- **Jogabilidade garantida.** Com uma única pilha, a triagem não tem solução quando as evidências
  válidas chegam no padrão "médio, maior, menor" de horário. O gerador da Fase 5 descarta esses
  lotes de forma reproduzível pela seed. Também foi preciso detectar um segundo tipo de impasse
  (válida sob válida posterior na pilha), que a regra inicial não previa.
- **Colisões na AVL.** Guardar o estado completo em cada nó, e não só a chave, foi o que permitiu
  distinguir repetidos de colisões e tornar o erro de uma chave incompleta visível ao jogador.
- **Desempenho do Bubble Sort** na medição, resolvido com a chave pré-calculada e tamanhos de lote
  adequados à interface.

### 10.2. Limitações

- As partidas ficam em memória: reiniciar o servidor encerra as partidas em andamento.
- O custo dos canais é uniforme; a garantia de menor custo da BFS depende disso.
- Na Fase 2, com as evidências do enunciado, a solução ideal usa a pilha para uma única evidência;
  o comportamento LIFO aparece sobretudo nos erros e no Desfazer.
- A DFS para na primeira solução; não explora todas as possibilidades (admitido pela seção 9.2).
- A AVL não implementa remoção, que o jogo não usa.
- Os tempos medidos valem para a máquina registrada; comparações entre máquinas exigem cautela.

### 10.3. Melhorias possíveis

Persistência das partidas; custos variáveis nos canais com um algoritmo de caminho mínimo
ponderado (o A* já trabalharia com custos variáveis); mapas e enigmas gerados por seed; outros
itens de extensão da seção 18 (modo cooperativo, editor também da triagem); hospedagem em um provedor de aplicações Python.

### 10.4. Conclusão

O objetivo do EP foi atingido: *Urna Lógica* tem cinco fases integradas numa campanha jogável no
navegador, com feedback a cada ação, reinício e conclusão. As estruturas de dados (vetor de
registros, pilha, fila, lista duplamente ligada e árvore AVL) são implementações próprias e cada uma
cumpre um papel no jogo. Os algoritmos exigidos (Bubble, Merge e Quick Sort; BFS iterativa e DFS
recursiva) foram implementados, medidos e comparados. O solver explora o espaço de estados usando
as mesmas regras do modo manual. Os 646 testes automatizados cobrem os casos mínimos da seção 15 e
todos passam. Os itens técnicos do checklist da seção 19 são atendidos, como detalham as seções 2 a 8
deste relatório. Como bônus (seção 18), as estruturas são visualizadas com animação dentro das
próprias fases (seção 6.5), o solver compara BFS e DFS com uma busca heurística A* (seção 6.4), e um
editor monta novos mapas verificados pelo solver (seção 6.6).

Mais do que a soma das partes, o projeto mostrou na prática três ideias da disciplina:

- **A escolha do algoritmo muda o resultado, não só o tempo.** Ordenações sucessivas só preservam o
  desempate com algoritmos estáveis. Na Fase 1, a mesma sequência de passadas que funciona com o
  Merge Sort falha com o Quick Sort.
- **A chave de estado define o que a busca consegue ver.** Com chave só de posição, a exploração
  registra 10 colisões e não encontra rota; com a chave completa, encontra a rota de custo 5 sem
  nenhuma colisão. Um controle de visitados mal projetado não deixa a busca apenas mais lenta: deixa
  a busca errada.
- **BFS e DFS respondem perguntas diferentes.** A BFS garantiu o custo mínimo em todos os cenários
  (5, 6, 8 e 10), ao preço de uma fronteira de até 92 estados. A DFS guardou só o caminho atual
  (fronteira de no máximo 12), mas gastou toda a folga de créditos. Por isso cada uma foi usada onde
  faz sentido: DFS para responder "ainda existe saída?", BFS para encontrar a melhor rota.

As medições confirmaram a análise teórica: o crescimento quadrático do Bubble Sort contra o n·log n
do Merge Sort, e a altura da AVL sempre abaixo do limite de 1,44·log₂(n + 2).
