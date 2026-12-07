# Etapa 2 — Especificação das regras

> Documento de trabalho da Etapa 2 do roteiro (seção 13 do enunciado): regras escritas como
> condições verificáveis. Base para a seção 2 do relatório técnico.

## Fase 1 — O Arquivo Embaralhado

### 1.1. Lote de registros

**Geração.** Os registros são **gerados** por uma rotina com seed (não carregados de arquivo), o que
atende ao RF03 e ao entregável "rotina reproduzível de geração dos dados". Uma segunda rotina
embaralha o vetor usando a mesma seed.

**Tamanhos.**

| Uso | Tamanho | Motivo |
|---|---|---|
| Jogo (o que o jogador vê) | 15 registros | Cabe na tela; o jogador consegue conferir a ordem visualmente. |
| Medição de desempenho | 100, 500 e 2.000 | Torna visível a diferença entre O(n²) e O(n log n). Com 15 registros todos os algoritmos levam < 1 ms. Revisado na Etapa 6: com 5.000 a medição levava ~20 s (Bubble ~4 s por execução); com 2.000 leva ~3 s e o Bubble ainda é ~65× mais lento que o Merge. |
| Testes | 0, 1 e casos específicos | Exigidos pela seção 15 (vetor vazio, um registro etc.). |

**Valores dos campos.**

| Campo | Valores |
|---|---|
| `id_registro` | `VR-0001`, `VR-0002`… sequencial e único |
| `zona` | 1 a 3 |
| `secao` | 1 a 4 (em cada zona) |
| `opcao` | 1 a 5 |
| `timestamp` | entre 17:00:00 e 19:00:00 (janela da apuração no cenário) |
| `status` | todos começam `PENDENTE` |

**Casos do enigma (seção 5.3 do enunciado).**

- *Mesma zona e seção* (empate que exige o horário como desempate): garantido pelo princípio da casa
  dos pombos — 3 zonas × 4 seções = 12 combinações para 15 registros.
- *Mesmo horário em zonas diferentes*: improvável ao acaso (7.200 segundos possíveis), por isso o
  gerador **força** ao menos um par de registros nessa situação.

### 1.2. Medição de desempenho

- Fica disponível na tela **Resultados** do menu principal, por um botão "Executar medição"; o mesmo
  código pode ser chamado por script para gerar as tabelas do relatório.
- Para cada tamanho (100, 500, 2.000), os três algoritmos recebem **cópias do mesmo vetor
  embaralhado** (mesma seed), para a comparação ser justa.
- **Tempo**: cada combinação tamanho × algoritmo é executada **5 vezes**; informa-se a média
  (seção 15.1: registrar o número de repetições).
- **Comparações e movimentações**: contadas uma única vez, pois são determinísticas para a mesma
  entrada (exige pivô determinístico no Quick Sort — a definir).
- O relatório confronta os valores medidos com a previsão teórica (≈ n²/2 comparações no Bubble;
  ≈ n·log₂n no Merge/Quick).

### 1.3. Critérios de ordenação

**Montagem da chave.** O jogador monta a chave de ordenação escolhendo até 3 campos, em ordem
(1º critério obrigatório; 2º e 3º opcionais), e o algoritmo (Bubble, Merge ou Quick).

- Campos disponíveis: `zona`, `secao`, `timestamp`, `opcao`, `id_registro`.
- Sempre em ordem crescente.

**Ordenações sucessivas.** A lista **não** volta ao estado embaralhado entre uma ordenação e
outra: cada ordenação parte do resultado da anterior. O botão **"Reiniciar fase"** restaura o lote
embaralhado original (mesma seed) — ver 1.4.

**Interpretação do enigma (seção 5.3 do enunciado).** A pergunta "qual algoritmo e qual critério
garantem a ordem solicitada?" tem duas respostas válidas, ambas jogáveis:

| Caminho | Como | Algoritmos que garantem a ordem |
|---|---|---|
| Chave composta | Uma ordenação com zona → seção → horário | Bubble, Merge e Quick |
| Passadas sucessivas | Ordenar por horário, depois por seção, depois por zona (do critério menos para o mais importante) | Somente os **estáveis**: Bubble e Merge |

O Quick Sort não é estável e pode desfazer a ordem deixada pela passada anterior. Mesmo quando
acerta por acaso (depende da seed), ele **não garante** a ordem — a ÍRIS comenta isso no feedback.

**Requisitos de implementação decorrentes.**

- Bubble Sort só troca quando o elemento é estritamente maior (preserva estabilidade).
- Merge Sort, em caso de empate, toma primeiro o elemento da metade esquerda (preserva estabilidade).
- O gerador evita **empate total** (mesma zona, seção e horário), para que exista uma única ordem
  correta.

### 1.4. Validação, sucesso e feedback

A validação roda **automaticamente após cada ordenação** e sempre usa a regra da auditoria,
independentemente do critério escolhido pelo jogador.

**Condições verificáveis.**

| # | Condição | Definição |
|---|---|---|
| V1 | Integridade | `len(lista) == len(lote_original)` e `{id_registro da lista} == {id_registro do lote}`, sem repetições. |
| V2 | Ordem da auditoria | Para todo `i` em `0..n-2`: `chave(r[i]) < chave(r[i+1])`, com `chave(r) = (zona, secao, timestamp)`. |

**Sucesso** = V1 e V2 verdadeiras →
- mensagem: "Lote aceito pela auditoria. 15 registros preservados. Selo da Ordem conquistado!";
- todos os registros passam de `PENDENTE` para `CONFERIDO`;
- **Selo da Ordem** concedido (não é perdido se o jogador continuar ordenando depois).

**Falha em V2** → mensagem com o **primeiro** par fora de ordem e o campo responsável.
Ex.: "Lote recusado. Posições 4 e 5: ambos na zona 2, mas a seção 3 aparece antes da seção 1."

**Dica de estabilidade** → quando (1) houve mais de uma ordenação desde o início da fase
(passadas sucessivas), (2) algum algoritmo instável foi usado nelas e (3) o primeiro par fora de
ordem empatou na chave da última ordenação: "Esses registros empataram na última ordenação
(zona), então a ordem entre eles dependia das passadas anteriores. Em ordenações sucessivas, só
algoritmos estáveis preservam essa ordem — e o Quick Sort não é estável." Na primeira ordenação
(lista embaralhada), um par empatado indica critério incompleto, não instabilidade — sem dica.

**Sempre exibido** após uma ordenação: lista resultante, algoritmo, número de comparações,
número de movimentações e tempo.

**Regras complementares.**
- Tentativas ilimitadas, sem penalidade.
- Um único botão, **"Reiniciar fase"**: restaura o lote embaralhado original, volta os registros
  para `PENDENTE` e **remove o Selo da Ordem**, se já conquistado (regra geral de reinício —
  ver `01-escopo-e-narrativa.md`, seção 5).

## Fase 2 — A Central de Triagem

### 2.1. Evidências e regras de custódia

A sequência de custódia **não é fixa no código**: ela decorre de regras aplicadas aos atributos
das evidências (seção 6.3 do enunciado). Na leitura digital do jogo, as evidências são **pacotes
de log** da rede de auditoria.

| Evidência | Horário do lacre | Assinatura |
|---|---|---|
| E1 | 17:20 | válida |
| E2 | 17:05 | válida |
| E3 | 17:09 | inválida |
| E4 | 17:12 | válida |
| E5 | 17:26 | inválida |
| E6 | 17:31 | válida |

As evidências chegam na fila de entrada na ordem E1, E2, E3, E4, E5, E6.

**Regras de custódia.**
- **R1** — Só entram na custódia evidências com assinatura válida; as inválidas vão para a
  quarentena.
- **R2** — A custódia segue a ordem crescente do horário do lacre.

Aplicando R1 e R2: válidas = {E1, E2, E4, E6}; em ordem de horário → **E2 → E4 → E1 → E6**,
a sequência pedida pelo enunciado. As mesmas regras serão reaproveitadas na Fase 5, com
evidências derivadas dos registros divergentes.

A sequência é **exibida ao jogador** como objetivo ("Custódia esperada"), como o enunciado a
apresenta (seção 6.3): o desafio é montá-la com a fila e a pilha, não adivinhá-la. Ela é calculada
pelas regras a partir das evidências (`Triagem.custodia_esperada`), nunca fixada no código; os
itens já na custódia aparecem marcados e o próximo esperado, em destaque.

### 2.2. Estruturas e seu papel

| Estrutura | Tipo | Na história | Papel no jogo |
|---|---|---|---|
| Fila de entrada | Fila (FIFO) | Pacotes de log chegando da rede, na ordem em que foram recuperados | Impõe a ordem de chegada: só a frente pode sair; não é possível pular evidências. |
| Lista de custódia | Lista ligada | Trilha oficial de evidências (produto da fase) | Recebe evidências **sempre no fim**, respeitando R1 e R2. |
| Quarentena | Lista ligada | Depósito de pacotes com assinatura inválida | Evidências inválidas não entram na custódia, mas nunca são apagadas (integridade). |
| Pilha temporária | Pilha (LIFO) | Bancada de espera do analista | Guarda evidências válidas que chegaram antes da sua vez. Só o topo pode sair. |
| Histórico | Pilha (LIFO) | Registro interno do sistema | Não é manipulado diretamente; permite o Desfazer. |

O jogador vê cada evidência como um cartão (identificador, horário do lacre, assinatura) e a fila
inteira, podendo planejar. A ÍRIS apresenta R1 e R2 na abertura da fase.

**Raciocínio esperado** para a evidência na frente da fila:
1. Assinatura inválida → quarentena (R1).
2. Válida, mas ainda falta chegar evidência válida com horário anterior → pilha (espera).
3. Caso contrário → custódia.
Após cada aceitação, verificar se chegou a vez do topo da pilha.

### 2.3. Ações e condições

Cada ação é verificada por uma função que recebe a estrutura e o elemento e retorna aceito/recusado
com mensagem explicativa (seção 6.3 do enunciado). Uma ação recusada **não altera nenhuma
estrutura** (seção 6.4).

| Ação | Condições para ser aceita | Exemplo de recusa |
|---|---|---|
| Aceitar da fila (frente da fila → fim da custódia) | fila não vazia; R1; R2 (horário posterior ao da última evidência da custódia) | "E3 tem assinatura inválida e não pode entrar na custódia." |
| Guardar na pilha (frente da fila → topo da pilha) | fila não vazia | "A fila de entrada está vazia." |
| Aceitar da pilha (topo da pilha → fim da custódia) | pilha não vazia; R1; R2 | "E2 (17:05) não pode entrar: a custódia já termina em E4 (17:12)." |
| Quarentena (frente da fila ou topo da pilha → quarentena) | origem não vazia; assinatura inválida | "E1 tem assinatura válida e não pode ir para a quarentena." |
| Desfazer | histórico não vazio | "Nenhuma ação para desfazer." |

Toda ação aceita (exceto o próprio Desfazer) é empilhada no histórico; Desfazer desempilha a ação
mais recente e reverte seu efeito.

### 2.4. Sucesso e impasse

- **Sucesso**: fila e pilha temporária vazias, e custódia contendo todas as evidências válidas
  (a ordem já é garantida por R2) → **Selo da Custódia**.
- **Impasse**: existe evidência válida ainda não processada (na fila ou na pilha) com horário
  anterior ao da última evidência da custódia. O jogo avisa: "Impasse: E2 (17:05) não poderá mais
  entrar na custódia. Use Desfazer ou Reinicie a fase."
- **Impasse na pilha** (acrescentado na implementação): uma evidência válida está **sob** outra
  válida de horário posterior. A de baixo precisa entrar primeiro, mas só sai da pilha depois da
  de cima — nenhuma sequência de ações resolve. Ex.: guardar E2 e depois E4 na pilha.
- **Desfazer de ações da fila**: a fila não permite inserir na frente (FIFO); para devolver a
  evidência à frente, a fila é reconstruída com ela primeiro — O(n), com n ≤ 10.

**Exemplo de solução** (deduzida pelas regras, não codificada): E1 → pilha; E2 → custódia;
E3 → quarentena; E4 → custódia; E1 (pilha) → custódia; E5 → quarentena; E6 → custódia.

**Limitação conhecida**: com a ordem de chegada e a custódia fixadas pelo enunciado, a solução
ideal usa a pilha temporária para uma única evidência (E1). O comportamento LIFO aparece nos
erros do jogador (impasse) e no Desfazer.

### 2.5. Uso da lista ligada

No jogo: inserção no fim (aceitar), remoção do fim (desfazer uma aceitação), busca (verificar se
a evidência já está na custódia) e percurso (exibição). A implementação terá todas as operações
(início, meio e fim), testadas conforme a seção 15. A escolha entre lista simplesmente ou
duplamente ligada será feita na Etapa 3.

## Fase 3 — O Mapa das Seções

### 3.1. Mapa (rede de auditoria)

Grafo **não dirigido**: na leitura digital, um canal de rede funciona nos dois sentidos; as
restrições ficam nas portas, não na direção das arestas. 8 vértices e 10 canais (mínimo exigido
pela seção 7.1).

```
 A ───── B ───── H ───── F [aut]
 │     ╱       ╱ │
 │   ╱       ╱   │
 │ ╱       ╱     │
 C ──────╯       D        (beco: liga-se só a H e G)
 │               │
 E ───────────── G [seq]
```

| Vértice | Sistema | Papel |
|---|---|---|
| A | Central de Auditoria | Ponto de partida |
| B | Arquivo Norte | Passagem |
| C | Arquivo Sul | Passagem / bifurcação |
| D | Unidade Leste | Contém a **pista de autenticação** |
| E | Unidade Oeste | Contém a **pista de sequência** |
| F | Centro de Validação | Destino; entrada exige autenticação |
| G | Arquivo Oeste | Entrada exige a pista de sequência |
| H | Nó de Retransmissão | Única passagem até o destino; atravessado duas vezes nas rotas leste |

Canais: A–B, A–C, B–C, B–H, C–H, H–F, H–D, C–E, E–G, G–D.

**Decisão de projeto — D como beco sem saída.** Não há canal D–F: quem coleta a autenticação em D
precisa voltar por H. Assim, H é visitado **sem** e **com** a autenticação na mesma partida, o que
produz naturalmente o enigma da Fase 4 ("o estado que parece igual", seção 8.2).

**Regras da seção 7.5 do enunciado** (ambas vêm do enunciado; nenhuma porta extra foi criada):
- Entrar em **F** exige a pista de autenticação.
- Entrar em **G** (Arquivo Oeste) exige a pista de sequência.

A inconsistência do enunciado ("Unidade Oeste" na tabela × "Arquivo Oeste" na seção 7.5) é
resolvida mantendo os dois: a Unidade Oeste (E) guarda a pista; o Arquivo Oeste (G) exige a pista.

**Rotas** (custo em número de canais):

| Rota | Canais | Válida? |
|---|---|---|
| A → B → H → F | 3 (mais curta) | Não: chega a F sem autenticação |
| A → B → H → D → H → F | 5 | Sim — rota leste pelo norte (mais curta válida) |
| A → C → H → D → H → F | 5 | Sim — rota leste pelo sul |
| A → C → E → G → D → H → F | 6 | Sim — rota oeste (caminho alternativo) |
| A → B → H → D → G | — | Não: entra em G sem a pista de sequência |

- Bifurcações: A (B/C), B (A/C/H), C (A/B/E/H), H (B/C/D/F), D (G/H), E (C/G), G (D/E).
- Ciclos: A–B–C; B–C–H; C–H–D–G–E–C.
- A pista de sequência **não é necessária** para vencer: a rota oeste é uma alternativa, e a regra
  do Arquivo Oeste é verificável (ex.: A → B → H → D → G deve ser recusado).

### 3.2. Pistas e portas

- **Coleta de pista**: automática ao entrar no vértice que a contém (D → autenticação;
  E → sequência). Pistas são permanentes durante a fase. Coletar não consome créditos.
- **Portas derivadas**: uma porta está liberada se, e somente se, o jogador possui a pista
  correspondente (F ← autenticação; G ← sequência). Não há ação separada para abrir portas
  (o enunciado admite "após coletar uma pista **ou** ativar um mecanismo" — seção 2.2).
- **Estado**: `portas_liberadas` aparece no estado e na interface, conforme o modelo mínimo da
  seção 7.3, mas é **calculado** a partir de `pistas_coletadas`. Por isso, a chave de estado da
  AVL (Fase 4) pode omiti-lo sem perder distinção — justificativa a constar no relatório.
- **Pistas ocultas**: o jogador vê os sistemas, os canais e as exigências das portas ("F exige
  autenticação", "G exige sequência"), mas **não** onde estão as pistas; descobre ao visitar
  (seção 7.4: "ao visitar determinados vértices, o jogador coleta uma evidência").

### 3.3. Créditos

- O jogador começa a Fase 3 com **6 créditos**; cada travessia de canal custa 1.
- Rotas leste custam 5 e a rota oeste custa 6: todas cabem; qualquer desvio além disso esgota os
  créditos (ex.: A → B → C → E → G → D → H → F custaria 7).
- Movimentos recusados (porta fechada, canal inexistente) **não** consomem créditos.
- O Desfazer devolve os créditos do movimento desfeito.

### 3.4. Modo manual: ações, verificações e feedback

**O jogador vê**: mapa (vértices visitados marcados, posição atual destacada), exigências das
portas (F e G) e painel de estado com os quatro componentes do modelo mínimo: posição, pistas
coletadas, portas liberadas e créditos restantes.

**Ações**: Mover (clicar em um sistema vizinho), Desfazer, Reiniciar fase (regra geral).

**Verificações ao mover** (nesta ordem; uma recusa não altera o estado nem consome créditos):

| # | Condição | Mensagem de recusa (exemplo) |
|---|---|---|
| M1 | Existe canal entre a posição atual e o destino | "Não há canal entre Arquivo Norte e Unidade Oeste." |
| M2 | A porta do destino está liberada | "Acesso negado: Centro de Validação exige a credencial de autenticação." |
| M3 | Créditos ≥ custo do canal | "Créditos insuficientes: o trajeto custa 1, restam 0." |

Movimento aceito → novo estado: posição = destino, créditos −1, coleta da pista do destino (se
houver), com mensagem "Pista encontrada na Unidade Leste: credencial de autenticação!".

**Estado já explorado** (seção 7.4): como os créditos sempre diminuem, o estado completo nunca
se repete. O jogo avisa quando o jogador volta a um vértice **com as mesmas pistas** que já tinha
nele antes: "Você já esteve no Arquivo Norte com as mesmas pistas e mais créditos. Esse trecho só
consumiu créditos."

**Sucesso**: entrar em F (exige autenticação) → **Selo da Rota**; exibe caminho percorrido e
créditos gastos.

**Impasse**: após cada movimento, verifica-se se ainda existe rota até F com os créditos
restantes. Se não existir: "Não há mais rota até o Centro de Validação com os créditos restantes.
Use Desfazer ou Reinicie a fase."

**Algoritmo da verificação de impasse: DFS recursiva.** A pergunta é apenas "existe alguma
rota?". A propriedade que distingue a BFS (menor número de arestas) não tem utilidade aqui — e
mostrar a rota mais curta entregaria a solução. A DFS pode parar na primeira rota encontrada e
guarda apenas o caminho atual. Quando não há rota (o impasse de fato), ambas exploram todos os
estados alcançáveis. Usa as mesmas regras (M1–M3) do modo manual.

- Caso-base 1: posição = F → existe rota.
- Caso-base 2: créditos esgotados ou estado já visitado na busca → ramo sem saída.
- Chamada recursiva: para cada movimento válido, testar a partir do novo estado.

### 3.5. Cenários de teste da seção 7.5

O solver e o modo manual devem recusar caminhos que violem as regras. Cenários mínimos:

| Cenário | Caminho tentado | Resultado esperado |
|---|---|---|
| T1 — mais curto sem autenticação | A → B → H → F | Recusado em H → F (M2: falta autenticação) |
| T2 — Arquivo Oeste sem sequência | A → B → H → D → G | Recusado em D → G (M2: falta sequência) |
| T3 — créditos insuficientes | A → B → C → E → G → D → H → F | Recusado em H → F (M3: 0 créditos) |
| T4 — rota leste | A → B → H → D → H → F | Aceito; 5 créditos |
| T5 — rota oeste | A → C → E → G → D → H → F | Aceito; 6 créditos |

## Fase 4 — O Cofre dos Estados

### 4.1. Objetivo e dinâmica

Na história, a ÍRIS tenta percorrer sozinha o mapa da Fase 3 e se perde, examinando repetidamente
as mesmas situações. O jogador organiza a **memória** dela (o cofre = árvore AVL de estados
visitados) escolhendo a **chave de estado**. O erro de uma chave incompleta é descoberto pela
consequência, não apenas explicado.

### 4.2. Montagem da chave

O jogador marca os componentes da chave: posição, pistas, créditos, portas liberadas. Cada
componente vem explicado ao lado, e o mapa da Fase 3 é exibido (só para consulta), para que as
letras dos sistemas façam sentido.

**Prévia (comparador)**: a cada marcação, a tela mostra dois pares de situações reais do mapa
(ambas visitadas pela BFS), cada par diferindo em um só componente que muda as ações possíveis, e
a chave que cada situação receberia com a escolha atual. Se as duas ficam com a mesma chave, a
tela avisa ("Mesma chave: a ÍRIS pularia a segunda situação").

| Par | Diferença | Por que importa |
|---|---|---|
| (H, {}, 2) × (H, {aut}, 2) | pistas | Com a autenticação, F se abre (enigma da seção 8.2 do enunciado) |
| (D, {aut}, 3) × (D, {aut}, 1) | créditos | Com 3 créditos ainda dá para ir de D a F; com 1, não |

A prévia concorda com a exploração: uma chave sem nenhum par confundido explora sem colisões, e
vice-versa (conferido por teste para as chaves da seção 4.4). "Portas" também distingue o primeiro
par, porque é derivada das pistas.

### 4.3. Exploração da ÍRIS

- Algoritmo: **BFS** sobre o espaço de estados, no mapa da Fase 3, a partir de A com 6 créditos,
  usando as mesmas regras M1–M3 do modo manual. Com custo uniforme, a BFS explora em níveis e
  torna previsível o que o jogador observa; a DFS fica para a comparação no solver (Fase 5).
- Para cada estado gerado, a ÍRIS gera a chave com os componentes escolhidos e **busca** no cofre:

| Resultado da busca | Classificação | Ação |
|---|---|---|
| Chave não encontrada | Estado novo | Insere no cofre e o enfileira para expansão |
| Chave encontrada, estado guardado idêntico | **Repetido** | Descarta (não expande de novo) |
| Chave encontrada, estado guardado diferente | **Colisão** | Descarta — dois estados distintos receberam a mesma chave |

- Cada nó do cofre guarda a chave **e** o estado completo, o que permite detectar colisões mesmo
  quando, por sorte, a rota ainda é encontrada.
- Controles: "Próximo passo" e "Executar tudo".
- Exibição: objetivo da fase (as duas exigências da seção 4.6, marcadas ao serem cumpridas),
  fila da BFS, estado atual, chave, resultado da busca, árvore AVL **a cada passo** (chave curta,
  altura e fator de balanceamento de cada nó, com os nós do último passo em destaque e um quadro
  "Como ler um nó" que decompõe a chave do nó do topo), registro de rotações (tipo e nó) e contadores (inseridos,
  repetidos, colisões, rotações, altura).

### 4.4. Resultado por tipo de chave

| Chave | Resultado esperado |
|---|---|
| Só posição | Falha: (H, {}, 4) entra no cofre antes; (H, {aut}, 2) colide e é descartado → "Não encontrei rota." |
| Posição + créditos | Falha: colisões entre estados com e sem pistas (ex.: H com 2 créditos chegando por D colide com H com 2 créditos sem a autenticação) → "Não encontrei rota." |
| Posição + pistas | Rota encontrada, mas com colisões entre estados com créditos diferentes ("Tive sorte") |
| **Posição + pistas + créditos** | Rota encontrada, **0 colisões**, repetidos descartados |
| Acima + portas | Mesmo resultado; a ÍRIS comenta que portas não acrescentam distinção (são derivadas das pistas) |

Conferido na Etapa 9 com a BFS no mapa da Fase 3: só posição → sem rota, 10 colisões; posição +
créditos → sem rota, 10 colisões; posição + pistas → rota de custo 5 com 21 colisões; chave
completa → rota de custo 5, 0 colisões, 67 estados no cofre (altura 7, 29 rotações).

Este é o enigma da seção 8.2: no mesmo vértice H, com e sem a autenticação, os estados permitem
ações diferentes e não podem compartilhar a chave.

### 4.5. Consulta ao cofre (seção 8.3)

Após uma exploração bem-sucedida, a ÍRIS pede que o jogador busque **um estado visitado** e **um
estado nunca visitado**. O jogador monta o estado (posição, pistas, créditos) e a tela destaca o
caminho percorrido na árvore até "encontrado" ou "não encontrado".

### 4.6. Sucesso

Exploração com rota encontrada **e** 0 colisões, **mais** as duas buscas (existente e inexistente)
→ **Selo da Memória**. Tentativas ilimitadas; cada nova exploração recomeça com o cofre vazio.

## Fase 5 — A Auditoria Final

Pipeline encadeado (ver `01-escopo-e-narrativa.md`, seção 4.1): o resultado de cada passo
alimenta o próximo.

### 5.1. Do lote às evidências

1. **Seleção do lote**: o jogador escolhe uma zona (1, 2 ou 3); o lote tem cerca de 10 registros
   dessa zona, gerados pela seed. A escolha é uma escolha de **dificuldade**: antes de escolher, a
   tela mostra um cartão por lote, do menor desafio para o maior, com o que o registro de alertas
   da falha revela: quantos registros têm alerta, quantos laudos serão exigidos no mapa (seções com
   evidência válida) e a rota mínima até o Centro de Validação (BFS). Na seed padrão: Zona 2 = 1
   laudo (básico, rota de 6), Zona 1 = 2 laudos (intermediário, 8), Zona 3 = 3 laudos (avançado, 8).
2. **Organização**: ordenação pela chave composta (mecânica da Fase 1). Ao validar, o jogo
   **confere** cada registro e marca como `DIVERGENTE` os registros problemáticos; os demais passam
   a `CONFERIDO`.
3. **Registros problemáticos** — efeitos técnicos da Falha de Sincronização, nunca indício de
   fraude (a narrativa afirma que nenhum registro foi necessariamente alterado):

| Divergência | Explicação na história | Evidência resultante |
|---|---|---|
| Identificador duplicado | A falha reenviou um pacote, gerando cópia do mesmo registro | Assinatura **inválida** (a segunda ocorrência é cópia espúria) → quarentena |
| Opção inexistente (fora de 1–5) | O código da opção foi corrompido na transmissão | Assinatura **válida** (registro autêntico, conteúdo a documentar) → custódia |

4. **Evidências**: cada registro divergente vira uma evidência, com horário do lacre = `timestamp`
   do registro e assinatura conforme a tabela.
5. **Fila da triagem**: as evidências entram na fila na ordem resultante da ordenação (seção →
   horário). Como a custódia exige ordem de horário (R2), evidências de seções diferentes chegam
   "fora de hora" e a pilha temporária se torna necessária (mecânica da Fase 2).

- A sequência de custódia **varia com a seed**: não há resposta fixa no código (seção 9.1).
- O caso "identificadores repetidos — rejeitar ou tratar" (seção 15) é **tratado** como
  divergência.
- O gerador controla a quantidade de divergências (3 opções inexistentes e 1 duplicado em 10
  registros) para a triagem ser sempre jogável.
- **Implementação (lógica das fases)**:
  - A cópia duplicada tem o mesmo identificador e os mesmos dados, com horário alguns segundos
    depois (o pacote reenviado). Na conferência, o registro de menor horário é o autêntico.
  - Com uma única pilha de espera, a triagem não tem solução se as válidas chegarem no padrão
    "médio, maior, menor" de horário (permutação 2-3-1). O jogo gera o lote da seed e, se ele
    cair nesse caso, gera o próximo (tentativa 1, 2…) — reproduzível pela seed.
  - V1 compara a **contagem** de cada identificador, para preservar a duplicata legítima.

### 5.2. Das evidências ao mapa

- **Cenários de comparação** (seção 9.1): o mapa da Fase 3 (8 vértices) é o **cenário 1**; a
  Fase 5 usa um mapa maior (~12 vértices), o **cenário 2**.
- **Laudos**: o mapa da Fase 5 tem uma Unidade de Seção para cada seção da zona (S1–S4); ao
  entrar nela, o jogador coleta o laudo da seção.
- **Regra de acesso ao Centro de Validação**: exige o laudo de **cada seção que possui evidência
  na custódia**. As seções exigidas variam com a seed, portanto o solver precisa de fato buscar.
- **Espaço de estados**: cresce com o número de seções exigidas (combinações de laudos
  coletados) — base para discutir o efeito das condições adicionais (seção 9.1).
- **Créditos calculados**: ao montar a fase, uma BFS calcula o custo mínimo da rota válida; o
  jogador recebe esse custo **+ 2** de folga. Garante solução e usa o solver como verificador.
- Mantém-se da Fase 3: regras M1–M3, Desfazer, detecção de impasse por DFS recursiva.

### 5.3. Mapa da Fase 5 (cenário 2)

```
            S1 ──── RN ──── S2
            │        │       │
 A ──────── RO ───── H ───── RL ──── F
 │          │        │       │
 B ──────── S3 ──── RS ──── S4
```

| Vértice | Sistema | Papel |
|---|---|---|
| A | Central de Auditoria | Partida |
| F | Centro de Validação | Destino; exige os laudos das seções com evidência na custódia |
| S1–S4 | Unidades das Seções 1 a 4 | Cada uma contém o laudo da sua seção |
| RO / RL | Roteadores Oeste / Leste | Entrada e saída da rede |
| RN / RS | Roteadores Norte / Sul | Ligam as seções ao núcleo |
| H | Nó de Retransmissão Central | Núcleo da rede |
| B | Arquivo de Backup | Acesso alternativo pelo sul |

16 canais: A–RO, A–B, RO–H, H–RL, RL–F, RO–S1, RO–S3, RL–S2, RL–S4, RN–S1, RN–S2, RN–H, RS–S3,
RS–S4, RS–H, B–S3.

- Simetria norte/sul e oeste/leste: toda combinação de seções exigidas tem solução e várias rotas.
- O atalho A → RO → H → RL → F (custo 4) é sempre inválido (nenhum laudo).
- Custo mínimo calculado pela BFS (Etapa 8): 6 para qualquer seção isolada e para {1, 2} e
  {3, 4}; 8 para {1, 3}, {1, 4}, {2, 3} e trios; 10 com as quatro seções.
- Exemplo com seções 1 e 3 exigidas: A → RO → S1 → RO → S3 → RS → H → RL → F (8) ou
  A → B → S3 → RO → S1 → RN → H → RL → F (8).
- Laudos **não** são ocultos: as Unidades de Seção são identificadas; o desafio é planejar a rota
  que coleta todos os laudos exigidos com os créditos disponíveis.
- Única condição de acesso: entrar em F. Não há outras portas.

### 5.4. Solver (modo automático)

O **modo automático** (seção 1.1 do enunciado) é o sistema buscando sozinho a solução com BFS e
DFS. Aparece em dois lugares, com o mesmo código:

- **Menu "Resolver"** (RF01): a ÍRIS **joga a partida inteira** sozinha, sem nenhuma escolha
  humana: usa a mesma seed fixa das partidas (42) e deriva dela a zona da Fase 5
  (`seed mod 3 + 1`). Cada fase é resolvida por busca (`game/jogador_automatico.py`), e a solução é
  jogada em uma partida separada pelos mesmos métodos do modo manual; a partida da pessoa não muda.
  - Fases 1 e 5 (ordenação): BFS sobre as ordenações possíveis (critério de 1 a 3 campos × algoritmo);
    cada sucessor é uma cópia do lote após uma ordenação aceita; o objetivo é a aprovação de V1 e V2.
    A BFS encontra a solução com o menor número de ordenações.
  - Fases 2 e 5 (triagem): BFS sobre as ações da triagem (sem Desfazer, pois a busca já volta
    atrás); cada ação passa por R1/R2; a chave do estado é o conteúdo de fila, pilha, custódia e
    quarentena.
  - Fases 3 e 5 (mapa): BFS e DFS no cenário da fase; a rota da BFS é jogada. O A* (bônus da
    seção 18) é executado só para a comparação.
  - Fase 4 (cofre): tenta as chaves de estado da menor para a maior até a BFS não ter colisões
    e consulta estados até achar um visitado e um nunca visitado.

  Se as regras recusarem alguma ação, a fase fica sem selo e a partida automática para ali, como
  no modo manual.
- **Final da Fase 5**: o jogo **valida** a rota feita manualmente pelo jogador (refazendo cada
  movimento pelas mesmas funções de regra) e **executa** o modo automático no mesmo cenário, para
  comparar ("A rota percorrida custou 9 créditos. Minha BFS encontrou uma de 8, e a DFS uma de 10.").
  Atende à seção 9.1: solução encontrada ou validada pelo solver; jogo manual e solver
  demonstrados.

**Algoritmos.**

| | BFS | DFS |
|---|---|---|
| Implementação | Iterativa, com a fila própria | Recursiva |
| Estados visitados | AVL com chave completa (posição, pistas, créditos) | A mesma AVL |
| Parada | Ao encontrar F com as condições atendidas | Na primeira solução encontrada |
| Garantia | Menor número de travessias (= menor custo, pois o custo é uniforme) | Apenas uma solução válida |

DFS recursiva (seção 9.2):
- Caso-base de sucesso: posição = F com as condições de acesso atendidas.
- Caso-base de falha: sem créditos, ou estado já presente no cofre.
- Chamadas recursivas: uma para cada movimento válido.

A DFS para na primeira solução porque o objetivo é provar que **existe** trilha consistente; a BFS
já fornece a rota mais curta para comparação (seção 9.2 admite não explorar todas as
possibilidades, com justificativa).

**Métricas por execução** (seções 9.1 e 15.1): caminho e custo; estados explorados; tamanho
máximo da fila (BFS) ou profundidade máxima da recursão (DFS); tempo; altura da AVL e número de
rotações.

**Árvore de busca** (seção 9.2): cada estado explorado é registrado com o estado pai e a ação que o
gerou. Exibição em formato recuado, com nós expansíveis e o caminho da solução destacado.

### 5.5. Cenários de comparação

| | Cenário 1 | Cenário 2 |
|---|---|---|
| Mapa | Fase 3 | Fase 5 |
| Vértices / canais | 8 / 10 | 12 / 16 |
| Condições | 2 pistas; portas em F e G | Até 4 laudos, conforme as seções exigidas |
| Créditos | 6 (fixo) | Custo mínimo + 2 (calculado por BFS) |
| Varia? | Não | Sim, conforme as seções exigidas |

Variações do cenário 2 para discutir o efeito das condições adicionais: 2a (1 seção exigida),
2b (2 seções), 2c (4 seções).

**No menu "Resolver"**, a partida automática percorre os dois cenários (Fase 3 e Fase 5 da
seed) e mostra a comparação BFS × DFS em cada um. As variações 2a, 2b e 2c ficam nas métricas
(`docs/05-metricas.md`), geradas por script.

### 5.6. Relatório de consistência e veredito

**Conteúdo.**

| Seção | Conteúdo |
|---|---|
| 1. Lote | Zona, total de registros, conferidos e divergentes (por tipo) |
| 2. Totais por opção | Contagem dos registros **conferidos** por opção, na ordem do código (1 a 5), **sem ranking** e sem destacar opção alguma (neutralidade — seção 1 do enunciado) |
| 3. Evidências | Lista de custódia (ordem de horário) e quarentena |
| 4. Rota | Caminho do jogador, créditos gastos, laudos coletados, resultado da validação |
| 5. Solver | Tabela BFS × DFS × A*: caminho, custo, estados explorados, tempo, AVL |
| 6. Veredito | "Trilha consistente" ou "inconsistente", com a lista de verificações |

**Ordenação no relatório** (seção 9.3): Merge Sort próprio (estável, O(n log n)) para ordenar a
quarentena por horário e a tabela do solver por estados explorados.

**Verificações do veredito** (refeitas do zero pelas mesmas regras):

| # | Verificação |
|---|---|
| C1 | Integridade da ordenação (V1) |
| C2 | Todos os registros problemáticos marcados como `DIVERGENTE`; nenhum registro correto marcado |
| C3 | Custódia contém todas as evidências válidas, em ordem de horário (R1, R2) |
| C4 | Quarentena contém todas as evidências inválidas |
| C5 | Rota do jogador válida pelas regras (refeita movimento a movimento) |
| C6 | Conferidos + divergentes = total do lote |

**Sucesso**: C1–C6 verdadeiras → "Trilha consistente" → **Selo da Verificação** e abertura do
**Cofre de Verificação** (fim do jogo).

**Observação**: como o jogo recusa ações inválidas ao longo do caminho, o veredito tende a ser
"consistente" sempre que o jogador chega ao fim. O valor do relatório está na **reverificação
independente**, que demonstra que o resultado decorre das regras e não de resposta
pré-programada (seção 9 do enunciado).
